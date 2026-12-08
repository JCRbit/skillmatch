#!/usr/bin/env bash
# Deploys, verifies and rolls back the SkillMatch demo (task P-07).
#
# Run it on the demo host, from a checkout that has this directory. It drives
# deploy/compose.demo.yaml with the images that publish-image.yml pushed, tagged with the full
# commit SHA. Tag immutability depends on registry policy; the previous release is tracked by
# its full SHA.
#
#   deploy/deploy.sh deploy <sha> [--force]     Pull, back up, migrate, start and verify <sha>.
#                                               If the new release is not healthy it goes back to the
#                                               previous one by itself and exits with status 1.
#   deploy/deploy.sh rollback [MODE]            Return to the previous release.
#                                                 (no MODE)    refused if the last deploy changed the
#                                                              database schema
#                                                 --code-only  keep the database as it is
#                                                 --restore-db restore the dump taken before the deploy
#   deploy/deploy.sh status                     Releases, containers and the version being served.
#   deploy/deploy.sh history                    What was deployed or rolled back, and when.
#   deploy/deploy.sh backup                     Dump the database now.
#   deploy/deploy.sh verify [sha]               Run the smoke test against the running demo.
#   deploy/deploy.sh seed                       Load the synthetic dataset (needs the seed from S-05).
#
# Configuration: deploy/demo.env (see deploy/demo.env.example). Never printed, never committed.
#   DEPLOY_ENV_FILE, DEPLOY_STATE_DIR, DEPLOY_BACKUP_DIR, DEPLOY_KEEP_BACKUPS (5),
#   DEPLOY_HEALTH_TIMEOUT in seconds (120) override the defaults.
#
# Exit status: 0 success, 1 the operation failed, 2 bad usage or configuration,
#              3 refused because it needs an explicit decision (see the message).

set -Eeuo pipefail
umask 077

DEPLOY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${DEPLOY_ENV_FILE:-${DEPLOY_DIR}/demo.env}"
STATE_DIR="${DEPLOY_STATE_DIR:-${DEPLOY_DIR}/.state}"
BACKUP_DIR="${DEPLOY_BACKUP_DIR:-${DEPLOY_DIR}/backups}"
KEEP_BACKUPS="${DEPLOY_KEEP_BACKUPS:-5}"
HEALTH_TIMEOUT="${DEPLOY_HEALTH_TIMEOUT:-120}"
SMOKE_SCRIPT="${DEPLOY_SMOKE_SCRIPT:-${DEPLOY_DIR}/../scripts/smoke_test_deployment.sh}"

EXIT_FAILED=1
EXIT_USAGE=2
EXIT_REFUSED=3

log() { printf '[deploy %s] %s\n' "$(date -u +%H:%M:%S)" "$*"; }
warn() { printf '[deploy %s] WARNING: %s\n' "$(date -u +%H:%M:%S)" "$*" >&2; }
die() {
  local code="$1"
  shift
  printf '[deploy %s] ERROR: %s\n' "$(date -u +%H:%M:%S)" "$*" >&2
  exit "${code}"
}

# --------------------------------------------------------------------------- configuration
# The env file is parsed, never sourced: a stray line must not be able to run code.
load_env() {
  [[ -f "${ENV_FILE}" ]] || die "${EXIT_USAGE}" "Missing ${ENV_FILE}. Copy deploy/demo.env.example to it and fill it in."
  local mode
  mode="$(stat -c '%a' "${ENV_FILE}" 2>/dev/null || stat -f '%Lp' "${ENV_FILE}" 2>/dev/null || echo 600)"
  if (( (8#${mode} & 077) != 0 )); then
    warn "${ENV_FILE} is readable by group or other users (mode ${mode}); run: chmod 600 ${ENV_FILE}"
  fi
  local key value
  local -A seen=()
  while IFS='=' read -r key value || [[ -n "${key}" ]]; do
    key="${key#"${key%%[![:space:]]*}"}"
    [[ -z "${key}" || "${key}" == \#* ]] && continue
    [[ "${key}" =~ ^[A-Z][A-Z0-9_]*$ ]] || die "${EXIT_USAGE}" "Invalid line in ${ENV_FILE}: only KEY=value lines and comments are allowed."
    [[ -z "${seen[${key}]+present}" ]] || die "${EXIT_USAGE}" "Duplicate variable '${key}' in ${ENV_FILE}."
    seen["${key}"]=1
    value="${value%$'\r'}"
    export "${key}=${value}"
  done <"${ENV_FILE}"
}

validate_env() {
  local name
  for name in SKILLMATCH_API_IMAGE SKILLMATCH_WEB_IMAGE POSTGRES_DB POSTGRES_USER POSTGRES_PASSWORD SKILLMATCH_AUTH_SERVICE_SECRET; do
    [[ -n "${!name:-}" ]] || die "${EXIT_USAGE}" "${name} is empty in ${ENV_FILE}."
  done
  local image_re='^[a-z0-9][a-z0-9._/-]*$'
  [[ "${SKILLMATCH_API_IMAGE}" =~ ${image_re} ]] || die "${EXIT_USAGE}" "SKILLMATCH_API_IMAGE must be a lower-case image name without a tag."
  [[ "${SKILLMATCH_WEB_IMAGE}" =~ ${image_re} ]] || die "${EXIT_USAGE}" "SKILLMATCH_WEB_IMAGE must be a lower-case image name without a tag."
  [[ "${SKILLMATCH_API_IMAGE}" != *:* && "${SKILLMATCH_WEB_IMAGE}" != *:* ]] || die "${EXIT_USAGE}" "Image names must not include a tag: the tag is the commit SHA given to 'deploy'."
  if ((${#SKILLMATCH_AUTH_SERVICE_SECRET} < 32)); then
    die "${EXIT_USAGE}" "SKILLMATCH_AUTH_SERVICE_SECRET must have at least 32 characters (the API refuses to start otherwise)."
  fi
  case "${SKILLMATCH_AUTH_SERVICE_SECRET}${POSTGRES_PASSWORD}" in
    *change-me* | *REPLACE* | *changeme*) die "${EXIT_USAGE}" "A secret in ${ENV_FILE} still looks like a placeholder." ;;
  esac
  [[ "${POSTGRES_PASSWORD}" =~ ^[A-Za-z0-9._~-]+$ ]] || die "${EXIT_USAGE}" "POSTGRES_PASSWORD must use URL-safe characters only (it is embedded in the database URL)."
  local http_port="${SKILLMATCH_HTTP_PORT:-8080}"
  [[ "${http_port}" =~ ^[0-9]{1,5}$ ]] || die "${EXIT_USAGE}" "SKILLMATCH_HTTP_PORT must be between 1 and 65535."
  http_port=$((10#${http_port}))
  (( http_port >= 1 && http_port <= 65535 )) || die "${EXIT_USAGE}" "SKILLMATCH_HTTP_PORT must be between 1 and 65535."
}

require_tools() {
  local tool
  for tool in docker curl gzip flock; do
    command -v "${tool}" >/dev/null 2>&1 || die "${EXIT_USAGE}" "'${tool}' is required on the host."
  done
  # `depends_on: condition: service_completed_successfully` needs Compose v2.20 or newer.
  local version major minor
  version="$(docker compose version --short 2>/dev/null || true)"
  version="${version#v}"
  major="${version%%.*}"
  minor="${version#*.}"
  minor="${minor%%.*}"
  if [[ ! "${major}" =~ ^[0-9]+$ || ! "${minor}" =~ ^[0-9]+$ ]] || ((major < 2 || (major == 2 && minor < 20))); then
    die "${EXIT_USAGE}" "Docker Compose v2.20 or newer is required (found '${version:-none}')."
  fi
}

require_sha() {
  [[ "${1:-}" =~ ^[0-9a-f]{40}$ ]] || die "${EXIT_USAGE}" "Expected the full 40-character commit SHA (the image tag), got '${1:-}'."
}

health_url() {
  printf 'http://127.0.0.1:%s' "${SKILLMATCH_HTTP_PORT:-8080}"
}

public_url() {
  if [[ -n "${SKILLMATCH_DOMAIN:-}" ]]; then
    printf 'https://%s' "${SKILLMATCH_DOMAIN}"
  else
    health_url
  fi
}

compose() {
  local files=(-f "${DEPLOY_DIR}/compose.demo.yaml")
  if [[ -n "${SKILLMATCH_DOMAIN:-}" ]]; then
    files+=(-f "${DEPLOY_DIR}/compose.demo.tls.yaml")
  fi
  docker compose --project-directory "${DEPLOY_DIR}" "${files[@]}" --env-file "${ENV_FILE}" "$@"
}

# --------------------------------------------------------------------------------- state
state_get() {
  local file="${STATE_DIR}/$1"
  if [[ -f "${file}" ]]; then tr -d '\r\n' <"${file}"; fi
}

state_set() {
  local tmp
  tmp="$(mktemp "${STATE_DIR}/.tmp.XXXXXX")"
  printf '%s\n' "$2" >"${tmp}"
  mv -f "${tmp}" "${STATE_DIR}/$1"
}

history_add() {
  printf '%s %s %s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$1" "${2:--}" "${3:--}" >>"${STATE_DIR}/history.log"
}

init_state() {
  mkdir -p "${STATE_DIR}" "${BACKUP_DIR}"
  chmod 700 "${STATE_DIR}" "${BACKUP_DIR}"
  exec 9>"${STATE_DIR}/lock"
  flock -n 9 || die "${EXIT_FAILED}" "Another deploy.sh operation is running on this host."
}

# ----------------------------------------------------------------------------- database
db_is_running() { compose ps --status running --services 2>/dev/null | grep -qx 'db'; }

db_revision() {
  local revision
  revision="$(compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "select version_num from alembic_version"' 2>/dev/null)" || return 1
  revision="$(printf '%s' "${revision}" | tr -d '[:space:]')"
  [[ -n "${revision}" ]] || return 1
  printf '%s\n' "${revision}"
}

# Starts only the database, so it can be dumped before anything else changes.
ensure_db_up() {
  if ! db_is_running; then
    log "Starting the database to take a backup."
    SKILLMATCH_TAG="${1}" compose up -d --wait db >/dev/null
  fi
}

backup_db() {
  local file tmp
  # The PID keeps two backups taken within the same second apart.
  file="${BACKUP_DIR}/skillmatch-$(date -u +%Y%m%dT%H%M%SZ)-$$-${RANDOM}.sql.gz"
  tmp="${file}.partial"
  compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner' |
    gzip >"${tmp}" || {
    rm -f "${tmp}"
    return 1
  }
  mv -f "${tmp}" "${file}"
  printf '%s' "${file}"
}

prune_backups() {
  local old
  # Newest first; everything after the first KEEP_BACKUPS goes.
  while IFS= read -r old; do
    rm -f -- "${old}"
  done < <(ls -1t "${BACKUP_DIR}"/skillmatch-*.sql.gz 2>/dev/null | tail -n "+$((KEEP_BACKUPS + 1))")
}

restore_db() {
  local file="$1"
  [[ -f "${file}" ]] || die "${EXIT_FAILED}" "Backup ${file} does not exist."
  log "Restoring the database from ${file##*/} (data created since then is lost)."
  compose stop web api >/dev/null
  if ! gzip -dc "${file}" |
    compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -q' >/dev/null; then
    die "${EXIT_FAILED}" "Database restore failed. The web and API services remain stopped; inspect the database and restore operation before restarting the application."
  fi
}

# --------------------------------------------------------------------------- releases
pull_release() {
  local sha="$1"
  log "Pulling ${SKILLMATCH_API_IMAGE}:${sha} and ${SKILLMATCH_WEB_IMAGE}:${sha}"
  SKILLMATCH_TAG="${sha}" compose pull --quiet api web
}

# The tag is only a name; the label says which commit the image really came from.
check_labels() {
  local sha="$1" image revision
  for image in "${SKILLMATCH_API_IMAGE}" "${SKILLMATCH_WEB_IMAGE}"; do
    revision="$(docker image inspect --format '{{ index .Config.Labels "org.opencontainers.image.revision" }}' "${image}:${sha}")"
    if [[ "${revision}" != "${sha}" ]]; then
      die "${EXIT_FAILED}" "${image}:${sha} is labelled with revision '${revision}', not ${sha}. Refusing to run it."
    fi
  done
}

# `skip_migrate` is for running OLD code against a NEWER schema (rollback --code-only): the old
# image's Alembic does not know the newer revision and would refuse to start, so migrations are not
# run and only the API and the web are recreated.
start_release() {
  local sha="$1" skip_migrate="${2:-}"
  if [[ -n "${skip_migrate}" ]]; then
    log "Starting release ${sha:0:12} without running migrations."
    SKILLMATCH_TAG="${sha}" compose up -d --no-deps --remove-orphans api web
  else
    log "Starting release ${sha:0:12} (migrations run first)."
    SKILLMATCH_TAG="${sha}" compose up -d --remove-orphans
  fi
}

json_field() { sed -n "s/.*\"$1\" *: *\"\\([^\"]*\\)\".*/\\1/p" | head -n 1; }

# Healthy means: ready (database answers) and both the API and the web bundle report this commit.
wait_healthy() {
  local sha="$1" base deadline api_sha web_sha
  base="$(health_url)"
  deadline=$((SECONDS + HEALTH_TIMEOUT))
  while ((SECONDS < deadline)); do
    if curl --fail --silent --max-time 3 "${base}/ready" >/dev/null 2>&1; then
      api_sha="$(curl --fail --silent --max-time 3 "${base}/version" 2>/dev/null | json_field git_sha || true)"
      web_sha="$(curl --fail --silent --max-time 3 "${base}/version.json" 2>/dev/null | json_field git_sha || true)"
      if [[ "${api_sha}" == "${sha}" && "${web_sha}" == "${sha}" ]]; then
        log "Healthy: API and web both report ${sha:0:12}."
        return 0
      fi
    fi
    sleep 2
  done
  warn "Not healthy after ${HEALTH_TIMEOUT}s (API reports '${api_sha:-nothing}', web reports '${web_sha:-nothing}', expected ${sha:0:12})."
  compose ps >&2 || true
  local service
  for service in migrate api web; do
    echo "--- last log lines of ${service} ---" >&2
    compose logs --no-color --tail 30 "${service}" >&2 || true
  done
  return 1
}

run_smoke() {
  local sha="${1:-}" target="${SKILLMATCH_PUBLIC_URL:-}"
  [[ -n "${target}" ]] || target="$(public_url)"
  if [[ -x "${SMOKE_SCRIPT}" || -f "${SMOKE_SCRIPT}" ]]; then
    bash "${SMOKE_SCRIPT}" "${target}" ${sha:+"${sha}"}
  else
    warn "Smoke script not found at ${SMOKE_SCRIPT}; deployment verification cannot succeed."
    return 1
  fi
}

# ------------------------------------------------------------------------------ commands
cmd_deploy() {
  local sha="" force=0 arg
  for arg in "$@"; do
    case "${arg}" in
      --force) force=1 ;;
      *) [[ -z "${sha}" ]] && sha="${arg}" || die "${EXIT_USAGE}" "Unexpected argument '${arg}'." ;;
    esac
  done
  require_sha "${sha}"
  load_env
  validate_env
  require_tools
  init_state

  local current backup="" rev_before="" rev_after schema_changed=0
  current="$(state_get current)"
  if [[ "${sha}" == "${current}" && ${force} -eq 0 ]]; then
    log "${sha:0:12} is already the deployed release; verifying it (use --force to redeploy)."
    wait_healthy "${sha}" || die "${EXIT_FAILED}" "The deployed release is not healthy."
    return 0
  fi

  # Nothing running is touched until both images are here and are what they claim to be.
  pull_release "${sha}" || die "${EXIT_FAILED}" "Could not pull the images for ${sha}. Nothing was changed."
  check_labels "${sha}"

  if [[ -n "${current}" ]]; then
    ensure_db_up "${current}"
    backup="$(backup_db)" || die "${EXIT_FAILED}" "The pre-deploy backup failed. Nothing was changed."
    chmod 600 "${backup}"
    log "Backup: ${backup##*/}"
    rev_before="$(db_revision)" || die "${EXIT_FAILED}" "Could not read the current database schema revision. The release was not started; the backup was retained."
  fi

  if start_release "${sha}" && wait_healthy "${sha}"; then
    if ! rev_after="$(db_revision)"; then
      history_add deploy-failed "${sha}" "previous=${current:--} reason=revision-check"
      warn "Could not verify the database schema revision after starting ${sha}; restoring the pre-deploy backup before recovery."
      recover_after_failed_deploy "${current}" "${backup}" "${rev_before}" 1
      exit "${EXIT_FAILED}"
    fi
    if [[ -n "${rev_before}" && "${rev_before}" != "${rev_after}" ]]; then
      schema_changed=1
      log "The database schema changed (${rev_before} -> ${rev_after})."
    fi
    if ! run_smoke "${sha}"; then
      warn "Smoke test failed for ${sha}; reverting the release."
      history_add deploy-failed "${sha}" "previous=${current:--} reason=smoke-test"
      recover_after_failed_deploy "${current}" "${backup}" "${rev_before}"
      exit "${EXIT_FAILED}"
    fi

    state_set previous "${current}"
    state_set current "${sha}"
    state_set schema_changed "${schema_changed}"
    state_set last_backup "${backup}"
    history_add deploy "${sha}" "previous=${current:--} schema_changed=${schema_changed}"
    prune_backups
    log "Deployed ${sha}. Roll back with: deploy/deploy.sh rollback"
    return 0
  fi

  history_add deploy-failed "${sha}" "previous=${current:--}"
  recover_after_failed_deploy "${current}" "${backup}" "${rev_before}"
  exit "${EXIT_FAILED}"
}

# A release that never became healthy has not served users, so going back may restore the dump.
recover_after_failed_deploy() {
  local previous="$1" backup="$2" rev_before="$3" force_restore="${4:-0}" rev_now="" revision_status=0
  if [[ -z "${previous}" ]]; then
    warn "This was the first deploy: there is no earlier release. Stopping the failed one."
    compose stop web api >/dev/null || true
    return
  fi
  warn "Returning to ${previous:0:12}."
  if [[ "${force_restore}" != "1" ]]; then
    rev_now="$(db_revision)" || revision_status=$?
  fi
  if [[ "${force_restore}" == "1" || ${revision_status} -ne 0 || "${rev_now}" != "${rev_before}" ]]; then
    if [[ -n "${backup}" ]]; then
      warn "The database revision changed or could not be verified; restoring the pre-deploy backup."
      restore_db "${backup}"
    else
      die "${EXIT_FAILED}" "The database schema cannot be verified and there is no backup. Manual recovery is needed."
    fi
  fi
  if start_release "${previous}" && wait_healthy "${previous}"; then
    history_add auto-rollback "${previous}" "from-failed-deploy"
    warn "Rolled back to ${previous}. The failed release was not kept."
  else
    history_add auto-rollback-failed "${previous}" "-"
    die "${EXIT_FAILED}" "The previous release did not become healthy either. Manual recovery is needed (see docs/DEPLOYMENT.md)."
  fi
}

cmd_rollback() {
  local mode="" arg
  for arg in "$@"; do
    case "${arg}" in
      --code-only)
        [[ -z "${mode}" ]] || die "${EXIT_USAGE}" "Specify only one rollback mode: --code-only or --restore-db."
        mode="code-only"
        ;;
      --restore-db)
        [[ -z "${mode}" ]] || die "${EXIT_USAGE}" "Specify only one rollback mode: --code-only or --restore-db."
        mode="restore-db"
        ;;
      *) die "${EXIT_USAGE}" "Unknown option '${arg}'." ;;
    esac
  done
  load_env
  validate_env
  require_tools
  init_state

  local current previous changed backup
  current="$(state_get current)"
  previous="$(state_get previous)"
  changed="$(state_get schema_changed)"
  backup="$(state_get last_backup)"
  [[ -n "${previous}" ]] || die "${EXIT_REFUSED}" "There is no previous release recorded. Deploy a known SHA instead: deploy/deploy.sh deploy <sha>"

  if [[ "${changed}" == "1" && -z "${mode}" ]]; then
    die "${EXIT_REFUSED}" "The last deploy changed the database schema, so the previous code may not work with it.
  --restore-db  restore the dump taken before that deploy (data created since then is lost)
  --code-only   keep the database and run the previous code (only if its code tolerates the newer schema)"
  fi

  pull_release "${previous}" || die "${EXIT_FAILED}" "Could not pull the images for ${previous}. Nothing was changed."
  check_labels "${previous}"

  if [[ "${mode}" == "restore-db" ]]; then
    [[ -n "${backup}" && -f "${backup}" ]] || die "${EXIT_FAILED}" "The pre-deploy backup is not available; use --code-only or restore manually."
    ensure_db_up "${current:-${previous}}"
    log "Safety copy of the current database before restoring."
    local safety
    safety="$(backup_db)" || die "${EXIT_FAILED}" "Could not take the safety backup. Nothing was changed."
    log "Safety backup: ${safety##*/}"
    restore_db "${backup}"
  fi

  start_release "${previous}" "$([[ "${mode}" == "code-only" ]] && echo skip || true)"
  wait_healthy "${previous}" || die "${EXIT_FAILED}" "The previous release is not healthy. See the log lines above."

  state_set current "${previous}"
  state_set previous ""
  state_set schema_changed 0
  state_set last_backup ""
  history_add rollback "${previous}" "from=${current:--} mode=${mode:-plain}"
  if ! run_smoke "${previous}"; then
    history_add rollback-smoke-failed "${previous}" "from=${current:--}"
    die "${EXIT_FAILED}" "Rollback is running, but its smoke test failed. Review the public deployment before considering it verified."
  fi
  log "Rolled back to ${previous}."
}

cmd_status() {
  load_env
  validate_env
  require_tools
  mkdir -p "${STATE_DIR}"
  echo "current release : $(state_get current || true)"
  echo "previous release: $(state_get previous || true)"
  echo "schema changed  : $(state_get schema_changed || true)"
  echo
  if ! compose ps; then
    die "${EXIT_FAILED}" "Could not query the Compose service status."
  fi
  echo
  local url version
  url="$(public_url)"
  if ! version="$(curl --fail --silent --show-error --max-time 3 "${url}/version")"; then
    die "${EXIT_FAILED}" "Could not reach the API version endpoint at ${url}/version."
  fi
  printf 'serving /version (%s/version): %s\n' "${url}" "${version}"
}

cmd_history() {
  mkdir -p "${STATE_DIR}"
  if [[ -f "${STATE_DIR}/history.log" ]]; then cat "${STATE_DIR}/history.log"; else echo "No releases recorded yet."; fi
}

cmd_backup() {
  load_env
  validate_env
  require_tools
  init_state
  local current
  current="$(state_get current)"
  [[ -n "${current}" ]] || die "${EXIT_REFUSED}" "Nothing is deployed yet."
  ensure_db_up "${current}"
  local file
  file="$(backup_db)" || die "${EXIT_FAILED}" "The backup failed."
  chmod 600 "${file}"
  prune_backups
  log "Backup written: ${file}"
}

cmd_verify() {
  load_env
  validate_env
  require_tools
  local sha="${1:-}"
  [[ -n "${sha}" ]] || sha="$(state_get current || true)"
  run_smoke "${sha}"
}

cmd_seed() {
  load_env
  validate_env
  require_tools
  init_state
  local current data_dir cmd=()
  current="$(state_get current)"
  [[ -n "${current}" ]] || die "${EXIT_REFUSED}" "Deploy a release first."
  read -r -a cmd <<<"${SKILLMATCH_SEED_COMMAND:-python -m skillmatch.cli.seed --dataset /data/synthetic/v1}"
  ((${#cmd[@]} > 0)) || die "${EXIT_USAGE}" "SKILLMATCH_SEED_COMMAND must not be empty."
  data_dir="${SKILLMATCH_SEED_DATA_DIR:-${DEPLOY_DIR}/../data/synthetic/v1}"
  if [[ -z "${SKILLMATCH_SEED_COMMAND:-}" && ! -d "${data_dir}" ]]; then
    die "${EXIT_REFUSED}" "Synthetic dataset not found at ${data_dir}."
  fi
  local mounts=()
  if [[ -d "${data_dir}" ]]; then
    mounts=(-v "$(cd "${data_dir}" && pwd):/data/synthetic/v1:ro")
  fi
  # Check the built-in module only for the default command.
  if [[ -z "${SKILLMATCH_SEED_COMMAND:-}" ]]; then
    if ! SKILLMATCH_TAG="${current}" compose run --rm --no-deps migrate python -c \
      "import importlib.util, sys; sys.exit(0 if importlib.util.find_spec('skillmatch.cli.seed') else 3)" >/dev/null 2>&1; then
      die "${EXIT_REFUSED}" "The deployed image has no seed command (module skillmatch.cli.seed). The demo works, but it starts without synthetic data."
    fi
  fi
  log "Loading the synthetic dataset with: ${cmd[*]}"
  SKILLMATCH_TAG="${current}" compose run --rm "${mounts[@]}" migrate "${cmd[@]}"
}

usage() {
  sed -n '2,/^$/p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

main() {
  local command="${1:-}"
  shift || true
  case "${command}" in
    deploy) cmd_deploy "$@" ;;
    rollback) cmd_rollback "$@" ;;
    status) cmd_status ;;
    history) cmd_history ;;
    backup) cmd_backup ;;
    verify) cmd_verify "$@" ;;
    seed) cmd_seed ;;
    -h | --help | help) usage ;;
    *)
      usage >&2
      exit "${EXIT_USAGE}"
      ;;
  esac
}

main "$@"
