#!/usr/bin/env bash
# Tests of deploy/deploy.sh and scripts/smoke_test_deployment.sh (task P-07).
#
# Usage: bash scripts/test_deploy.sh
#
# They run without Docker, a network or a database: `docker` and `curl` are replaced by small
# stand-ins that keep their state in a temporary directory, so the logic that matters (order of
# operations, backups, health checks, automatic and manual rollback, refusals, no secret in the
# output) is exercised on every pull request. What they cannot prove is that the real images and
# containers behave; scripts/smoke_test_*.sh and the manual runbook cover that.
# Needs bash, python3, flock and gzip.

set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCRIPT="${ROOT}/deploy/deploy.sh"
SMOKE="${ROOT}/scripts/smoke_test_deployment.sh"

WORK="$(mktemp -d)"
SERVER_PID=""
trap 'rm -rf "${WORK}"; [[ -n "${SERVER_PID}" ]] && kill "${SERVER_PID}" 2>/dev/null; true' EXIT

total=0
failed=0

check() { # check DESCRIPTION  (condition evaluated by the caller: pass its status)
  local description="$1" status="$2"
  total=$((total + 1))
  if [[ "${status}" == "0" ]]; then
    echo "  ok   ${description}"
  else
    echo "  FAIL ${description}" >&2
    failed=$((failed + 1))
  fi
}
ok() { check "$1" "$?"; }

SHA_A="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
SHA_B="bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
SHA_C="cccccccccccccccccccccccccccccccccccccccc"
SECRET_VALUE="s3cr3t-value-that-must-never-be-printed-0123456789"
DB_PASSWORD="dbpassword0123456789abcdef"

# ------------------------------------------------------------------------------- doubles
STUBS="${WORK}/stubs"
mkdir -p "${STUBS}"

cat >"${STUBS}/docker" <<'STUB'
#!/usr/bin/env bash
# Stand-in for the docker CLI. State lives in $FAKE_DIR.
set -u
echo "docker $*" >>"${FAKE_DIR}/calls.log"
tag="${SKILLMATCH_TAG:-}"
if [[ "${1:-}" == "image" && "${2:-}" == "inspect" ]]; then
  image="${*: -1}"
  if [[ -n "${FAKE_LABEL_MISMATCH:-}" ]]; then echo "0000000000000000000000000000000000000000"; else echo "${image##*:}"; fi
  exit 0
fi
[[ "${1:-}" == "compose" ]] || exit 0
args=("$@")
sub=""
for a in "${args[@]:1}"; do
  case "${a}" in
    version | pull | up | down | stop | ps | exec | run | logs | config) sub="${a}"; break ;;
  esac
done
case "${sub}" in
  version) echo "2.30.0" ;;
  pull)
    echo "pulled ${tag}" >>"${FAKE_DIR}/events.log"
    case " ${FAKE_PULL_FAIL:-} " in *" ${tag} "*) exit 1 ;; esac
    ;;
  up)
    only_db=0
    [[ " ${args[*]} " == *" db"* && " ${args[*]} " != *" api "* ]] && only_db=1
    touch "${FAKE_DIR}/dbup"
    if ((only_db)); then exit 0; fi
    echo "up ${tag}" >>"${FAKE_DIR}/events.log"
    case " ${FAKE_MIGRATE_FAIL:-} " in *" ${tag} "*) exit 1 ;; esac
    if [[ " ${args[*]} " != *"--no-deps"* ]]; then
      # The migration creates the schema on the first run and moves the revision when it has news.
      [[ -f "${FAKE_DIR}/db_rev" ]] || echo "rev-base" >"${FAKE_DIR}/db_rev"
      case " ${FAKE_MIGRATES:-} " in *" ${tag} "*) echo "rev-${tag:0:7}" >"${FAKE_DIR}/db_rev" ;; esac
    else
      echo "up-no-migrate ${tag}" >>"${FAKE_DIR}/events.log"
    fi
    echo "${tag}" >"${FAKE_DIR}/running"
    ;;
  stop | down) rm -f "${FAKE_DIR}/running"; echo "${sub}" >>"${FAKE_DIR}/events.log" ;;
  ps)
    [[ -z "${FAKE_PS_FAIL:-}" ]] || exit 1
    if [[ " ${args[*]} " == *"--services"* ]]; then [[ -f "${FAKE_DIR}/dbup" ]] && echo db; fi
    ;;
  logs) echo "fake log line" ;;
  exec)
    joined="${args[*]}"
    if [[ "${joined}" == *"version_num"* ]]; then
      calls=0
      [[ -f "${FAKE_DIR}/db_rev_calls" ]] && calls="$(cat "${FAKE_DIR}/db_rev_calls")"
      calls=$((calls + 1))
      echo "${calls}" >"${FAKE_DIR}/db_rev_calls"
      [[ "${FAKE_DB_REV_FAIL_ON_CALL:-}" != "${calls}" ]] || exit 1
      [[ -z "${FAKE_DB_REV_FAIL:-}" ]] || exit 1
      cat "${FAKE_DIR}/db_rev" 2>/dev/null || exit 1
    elif [[ "${joined}" == *"pg_dump"* ]]; then echo "-- rev: $(cat "${FAKE_DIR}/db_rev" 2>/dev/null || true)"
    elif [[ "${joined}" == *"psql"* ]]; then
      line="$(head -n 1)"
      echo "restore ${line}" >>"${FAKE_DIR}/events.log"
      [[ -z "${FAKE_RESTORE_FAIL:-}" ]] || exit 1
      echo "${line#-- rev: }" >"${FAKE_DIR}/db_rev"
    fi
    ;;
  run)
    if [[ "${args[*]}" == *"find_spec"* ]]; then
      [[ "${args[*]}" == *"skillmatch.cli.seed"* ]] || exit 3
      exit "${FAKE_SEED_AVAILABLE:-3}"
    fi
    echo "seed-run" >>"${FAKE_DIR}/events.log"
    ;;
esac
exit 0
STUB

cat >"${STUBS}/curl" <<'STUB'
#!/usr/bin/env bash
# Stand-in for curl: the "running" release answers /ready, /version and /version.json.
url="${*: -1}"
echo "curl ${url}" >>"${FAKE_DIR}/events.log"
[[ -z "${FAKE_CURL_FAIL:-}" ]] || exit 22
path="/${url#*://*/}"
running="$(cat "${FAKE_DIR}/running" 2>/dev/null || true)"
[[ -n "${running}" ]] || exit 7
case " ${FAKE_UNHEALTHY:-} " in *" ${running} "*) exit 22 ;; esac
case "${path}" in
  /ready) echo '{"status":"ok","checks":{"database":{"status":"ok"}}}' ;;
  /version) echo "{\"name\":\"SkillMatch API\",\"version\":\"0.1.0\",\"environment\":\"production\",\"git_sha\":\"${running}\"}" ;;
  /version.json) echo "{\"name\":\"skillmatch-web\",\"git_sha\":\"${running}\"}" ;;
  *) exit 22 ;;
esac
STUB
chmod +x "${STUBS}/docker" "${STUBS}/curl"

# A fresh host: env file, empty state and the doubles first in PATH.
new_host() {
  HOST="${WORK}/host-$1"
  export FAKE_DIR="${HOST}/fake"
  mkdir -p "${FAKE_DIR}"
  unset FAKE_PULL_FAIL FAKE_MIGRATES FAKE_MIGRATE_FAIL FAKE_UNHEALTHY FAKE_LABEL_MISMATCH FAKE_SEED_AVAILABLE FAKE_SMOKE_FAIL FAKE_PS_FAIL FAKE_CURL_FAIL FAKE_RESTORE_FAIL FAKE_DB_REV_FAIL FAKE_DB_REV_FAIL_ON_CALL
  export DEPLOY_ENV_FILE="${HOST}/demo.env"
  export DEPLOY_STATE_DIR="${HOST}/state"
  export DEPLOY_BACKUP_DIR="${HOST}/backups"
  export DEPLOY_HEALTH_TIMEOUT=2
  export DEPLOY_SMOKE_SCRIPT="${HOST}/smoke.sh"
  export PATH="${STUBS}:${ORIGINAL_PATH}"
  cat >"${DEPLOY_ENV_FILE}" <<ENV
# test environment
SKILLMATCH_API_IMAGE=example/skillmatch-api
SKILLMATCH_WEB_IMAGE=example/skillmatch-web
POSTGRES_DB=skillmatch
POSTGRES_USER=skillmatch
POSTGRES_PASSWORD=${DB_PASSWORD}
SKILLMATCH_AUTH_SERVICE_SECRET=${SECRET_VALUE}
SKILLMATCH_HTTP_PORT=8080
ENV
  chmod 600 "${DEPLOY_ENV_FILE}"
  cat >"${DEPLOY_SMOKE_SCRIPT}" <<'SMOKE'
#!/usr/bin/env bash
sha="${2:-}"
echo "smoke ${sha} ${1:-}" >>"${FAKE_DIR}/events.log"
case " ${FAKE_SMOKE_FAIL:-} " in
  *" ${sha} "*) echo "simulated smoke test failure" >&2; exit 1 ;;
esac
exit 0
SMOKE
  chmod +x "${DEPLOY_SMOKE_SCRIPT}"
}
ORIGINAL_PATH="${PATH}"

run() { OUTPUT="$("$@" 2>&1)"; STATUS=$?; }
events() { cat "${FAKE_DIR}/events.log" 2>/dev/null || true; }
state() { cat "${DEPLOY_STATE_DIR}/$1" 2>/dev/null | tr -d '[:space:]'; }

# ----------------------------------------------------------------------------- scenarios
echo "deploy.sh: configuration and refusals"
new_host config
run bash "${SCRIPT}" deploy short; [[ ${STATUS} -eq 2 ]]; ok "a short SHA is rejected (exit 2)"
run bash "${SCRIPT}" deploy "${SHA_A^^}"; [[ ${STATUS} -eq 2 ]]; ok "an upper-case SHA is rejected"
run bash "${SCRIPT}" nonsense; [[ ${STATUS} -eq 2 ]]; ok "an unknown command prints usage (exit 2)"
run bash "${SCRIPT}" --help; [[ ${STATUS} -eq 0 && "${OUTPUT}" == *"rollback"* ]]; ok "--help documents the commands"
new_host noenv; rm -f "${DEPLOY_ENV_FILE}"
run bash "${SCRIPT}" deploy "${SHA_A}"; [[ ${STATUS} -eq 2 && "${OUTPUT}" == *"demo.env.example"* ]]; ok "a missing env file points at the example"
new_host weak; sed -i 's/^SKILLMATCH_AUTH_SERVICE_SECRET=.*/SKILLMATCH_AUTH_SERVICE_SECRET=too-short/' "${DEPLOY_ENV_FILE}"
run bash "${SCRIPT}" deploy "${SHA_A}"; [[ ${STATUS} -eq 2 && "${OUTPUT}" == *"32 characters"* ]]; ok "a short token secret is rejected"
[[ "${OUTPUT}" != *"too-short"* ]]; ok "the rejected secret is not echoed"
new_host placeholder; sed -i 's/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=change-me-please-0123456789/' "${DEPLOY_ENV_FILE}"
run bash "${SCRIPT}" deploy "${SHA_A}"; [[ ${STATUS} -eq 2 && "${OUTPUT}" == *"placeholder"* ]]; ok "a placeholder password is rejected"
new_host tagged; sed -i 's#^SKILLMATCH_API_IMAGE=.*#SKILLMATCH_API_IMAGE=example/skillmatch-api:latest#' "${DEPLOY_ENV_FILE}"
run bash "${SCRIPT}" deploy "${SHA_A}"; [[ ${STATUS} -eq 2 && "${OUTPUT}" == *"tag"* ]]; ok "an image name with a tag is rejected"
new_host injection; echo 'x=$(touch '"${WORK}"'/pwned)' >>"${DEPLOY_ENV_FILE}"; echo 'lowercase=1' >>"${DEPLOY_ENV_FILE}"
run bash "${SCRIPT}" deploy "${SHA_A}"; [[ ${STATUS} -eq 2 && ! -e "${WORK}/pwned" ]]; ok "the env file is parsed, never executed"

new_host permissions
chmod 640 "${DEPLOY_ENV_FILE}"
run bash "${SCRIPT}" deploy "${SHA_A}"
[[ ${STATUS} -eq 0 && "${OUTPUT}" == *"readable by group or other users"* ]]; ok "group-readable env permissions produce a warning"

new_host duplicate_env
echo "SKILLMATCH_HTTP_PORT=8081" >>"${DEPLOY_ENV_FILE}"
run bash "${SCRIPT}" deploy "${SHA_A}"
[[ ${STATUS} -eq 2 && "${OUTPUT}" == *"Duplicate variable 'SKILLMATCH_HTTP_PORT'"* ]]; ok "duplicate environment keys are rejected"
[[ "$(events)" != *"up ${SHA_A}"* ]]; ok "duplicate environment keys are rejected before starting services"

new_host port_one
sed -i 's/^SKILLMATCH_HTTP_PORT=.*/SKILLMATCH_HTTP_PORT=9/' "${DEPLOY_ENV_FILE}"
run bash "${SCRIPT}" deploy "${SHA_A}"
[[ ${STATUS} -eq 0 ]]; ok "a one-digit valid HTTP port is accepted"

new_host port_zero
sed -i 's/^SKILLMATCH_HTTP_PORT=.*/SKILLMATCH_HTTP_PORT=0/' "${DEPLOY_ENV_FILE}"
run bash "${SCRIPT}" deploy "${SHA_A}"
[[ ${STATUS} -eq 2 && "${OUTPUT}" == *"between 1 and 65535"* ]]; ok "port zero is rejected"

new_host port_high
sed -i 's/^SKILLMATCH_HTTP_PORT=.*/SKILLMATCH_HTTP_PORT=65536/' "${DEPLOY_ENV_FILE}"
run bash "${SCRIPT}" deploy "${SHA_A}"
[[ ${STATUS} -eq 2 && "${OUTPUT}" == *"between 1 and 65535"* ]]; ok "a port above 65535 is rejected"

new_host tls_status
echo "SKILLMATCH_DOMAIN=demo.example.test" >>"${DEPLOY_ENV_FILE}"
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
[[ "$(events)" == *"curl http://127.0.0.1:8080/ready"* ]]; ok "TLS health checks use the loopback address"
[[ "$(events)" != *"curl https://demo.example.test/ready"* ]]; ok "TLS health checks do not depend on public DNS"
grep -Fq 'SITE_ADDRESS: "${SKILLMATCH_DOMAIN:?Set SKILLMATCH_DOMAIN to use the TLS overlay}, :8080"' "${ROOT}/deploy/compose.demo.tls.yaml"
ok "TLS Caddy site also listens on the local healthcheck port"
[[ "$(events)" == *"smoke ${SHA_A} https://demo.example.test"* ]]; ok "deployment smoke test uses the public HTTPS URL"
run bash "${SCRIPT}" status
[[ ${STATUS} -eq 0 && "${OUTPUT}" == *"https://demo.example.test/version"* ]]; ok "status uses HTTPS when a domain is configured"
[[ "$(events)" == *"curl https://demo.example.test/version"* ]]; ok "the version request uses the TLS URL"

new_host status_errors
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
export FAKE_PS_FAIL=1
run bash "${SCRIPT}" status
[[ ${STATUS} -eq 1 && "${OUTPUT}" == *"Could not query the Compose service status"* ]]; ok "status reports a Compose ps failure"
unset FAKE_PS_FAIL
export FAKE_CURL_FAIL=1
run bash "${SCRIPT}" status
[[ ${STATUS} -eq 1 && "${OUTPUT}" == *"Could not reach the API version endpoint"* ]]; ok "status reports an unreachable API version endpoint"

echo "deploy.sh: first and second deploy"
new_host happy
run bash "${SCRIPT}" deploy "${SHA_A}"; [[ ${STATUS} -eq 0 ]]; ok "the first deploy succeeds"
[[ "$(state current)" == "${SHA_A}" && -z "$(state previous)" ]]; ok "current is recorded, there is no previous yet"
[[ "$(events)" != *"restore"* && -z "$(ls "${DEPLOY_BACKUP_DIR}" 2>/dev/null)" ]]; ok "the first deploy takes no backup (nothing to protect)"
[[ "${OUTPUT}" != *"${SECRET_VALUE}"* && "${OUTPUT}" != *"${DB_PASSWORD}"* ]]; ok "no secret appears in the output"
[[ "$(grep -c . "${FAKE_DIR}/calls.log")" -gt 0 && "$(cat "${FAKE_DIR}/calls.log")" != *"${SECRET_VALUE}"* ]]; ok "no secret is passed on any docker command line"
run bash "${SCRIPT}" deploy "${SHA_B}"; [[ ${STATUS} -eq 0 ]]; ok "the second deploy succeeds"
[[ "$(state current)" == "${SHA_B}" && "$(state previous)" == "${SHA_A}" ]]; ok "the previous release is remembered"
ls "${DEPLOY_BACKUP_DIR}"/skillmatch-*.sql.gz >/dev/null 2>&1; ok "a database backup was taken before deploying"
[[ "$(stat -c '%a' "${DEPLOY_BACKUP_DIR}"/skillmatch-*.sql.gz | head -n 1)" == "600" ]]; ok "backups are private (mode 600)"
[[ "$(state schema_changed)" == "0" ]]; ok "no schema change is recorded when the revision did not move"
run bash "${SCRIPT}" deploy "${SHA_B}"; [[ ${STATUS} -eq 0 && "${OUTPUT}" == *"already the deployed release"* ]]; ok "redeploying the current SHA is a no-op"
[[ "$(events | grep -c "^up ${SHA_B}")" == "1" ]]; ok "...and did not restart anything"
run bash "${SCRIPT}" history; [[ "${OUTPUT}" == *"deploy ${SHA_A}"* && "${OUTPUT}" == *"deploy ${SHA_B}"* ]]; ok "history lists both deploys"

echo "deploy.sh: database revision lookup failures are fail-safe"
new_host revision_before_fail
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
export FAKE_DB_REV_FAIL_ON_CALL=2
run bash "${SCRIPT}" deploy "${SHA_B}"
[[ ${STATUS} -eq 1 && "${OUTPUT}" == *"Could not read the current database schema revision"* ]]; ok "a failed pre-deploy revision lookup aborts safely"
[[ "$(cat "${FAKE_DIR}/running")" == "${SHA_A}" && "$(events)" != *"up ${SHA_B}"* ]]; ok "the new release is never started when the old revision is unknown"
ls "${DEPLOY_BACKUP_DIR}"/skillmatch-*.sql.gz >/dev/null 2>&1; ok "the backup is retained when revision inspection fails"
unset FAKE_DB_REV_FAIL_ON_CALL

new_host revision_after_fail
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
export FAKE_MIGRATES="${SHA_B}"
export FAKE_DB_REV_FAIL_ON_CALL=3
run bash "${SCRIPT}" deploy "${SHA_B}"
[[ ${STATUS} -eq 1 && "${OUTPUT}" == *"Could not verify the database schema revision"* ]]; ok "a failed post-migration revision lookup fails the deploy"
[[ "$(events)" == *"restore"* && "$(cat "${FAKE_DIR}/db_rev")" == "rev-base" ]]; ok "an unverifiable post-migration revision forces database restoration"
[[ "$(cat "${FAKE_DIR}/running")" == "${SHA_A}" ]]; ok "the previous release runs after the forced database restore"
unset FAKE_MIGRATES FAKE_DB_REV_FAIL_ON_CALL

echo "deploy.sh: nothing running is touched when the release cannot be used"
new_host pullfail
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
export FAKE_PULL_FAIL="${SHA_B}"
run bash "${SCRIPT}" deploy "${SHA_B}"; [[ ${STATUS} -eq 1 && "${OUTPUT}" == *"Nothing was changed"* ]]; ok "a failed pull aborts"
[[ "$(events | grep -c '^up ')" == "1" && "$(state current)" == "${SHA_A}" ]]; ok "the running release was not restarted"
unset FAKE_PULL_FAIL
export FAKE_LABEL_MISMATCH=1
run bash "${SCRIPT}" deploy "${SHA_B}"; [[ ${STATUS} -eq 1 && "${OUTPUT}" == *"Refusing to run it"* ]]; ok "an image whose revision label differs from its tag is refused"
[[ "$(events | grep -c '^up ')" == "1" ]]; ok "...before anything was started"
unset FAKE_LABEL_MISMATCH

echo "deploy.sh: an unhealthy release is rolled back by itself"
new_host autorollback
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
export FAKE_UNHEALTHY="${SHA_B}"
run bash "${SCRIPT}" deploy "${SHA_B}"; [[ ${STATUS} -eq 1 ]]; ok "the deploy reports failure (exit 1)"
[[ "${OUTPUT}" == *"Rolled back to ${SHA_A}"* ]]; ok "...and says it rolled back"
[[ "$(cat "${FAKE_DIR}/running")" == "${SHA_A}" ]]; ok "the previous release is running again"
[[ "$(state current)" == "${SHA_A}" && -z "$(state previous)" ]]; ok "the recorded state is unchanged"
[[ "$(events)" != *"restore"* ]]; ok "the database was not restored (the schema did not change)"
run bash "${SCRIPT}" history; [[ "${OUTPUT}" == *"deploy-failed ${SHA_B}"* && "${OUTPUT}" == *"auto-rollback ${SHA_A}"* ]]; ok "history records the failure and the rollback"
unset FAKE_UNHEALTHY

echo "deploy.sh: a failed smoke test rolls back the release"
new_host smokerollback
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
export FAKE_SMOKE_FAIL="${SHA_B}"
run bash "${SCRIPT}" deploy "${SHA_B}"
[[ ${STATUS} -eq 1 && "${OUTPUT}" == *"Smoke test failed"* ]]; ok "a failed smoke test fails the deployment"
[[ "$(cat "${FAKE_DIR}/running")" == "${SHA_A}" ]]; ok "...and restores the previous running release"
[[ "$(state current)" == "${SHA_A}" && -z "$(state previous)" ]]; ok "...without recording the rejected release as current"
run bash "${SCRIPT}" history
[[ "${OUTPUT}" == *"deploy-failed ${SHA_B}"* && "${OUTPUT}" == *"auto-rollback ${SHA_A}"* ]]; ok "history records the smoke failure and automatic rollback"
unset FAKE_SMOKE_FAIL

new_host firstsmokefail
export FAKE_SMOKE_FAIL="${SHA_A}"
run bash "${SCRIPT}" deploy "${SHA_A}"
[[ ${STATUS} -eq 1 && "${OUTPUT}" == *"first deploy"* ]]; ok "a failed first-deploy smoke test returns failure"
[[ ! -f "${FAKE_DIR}/running" && -z "$(state current)" ]]; ok "...and stops the rejected first release"
run bash "${SCRIPT}" history
[[ "${OUTPUT}" == *"deploy-failed ${SHA_A}"* ]]; ok "history records the failed first deployment"
unset FAKE_SMOKE_FAIL

new_host schemafail
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
export FAKE_MIGRATES="${SHA_B}" FAKE_UNHEALTHY="${SHA_B}"
run bash "${SCRIPT}" deploy "${SHA_B}"; [[ ${STATUS} -eq 1 ]]; ok "a failing release that migrated the schema fails the deploy"
[[ "$(events)" == *"restore -- rev: "* ]]; ok "the pre-deploy dump is restored automatically"
[[ "$(cat "${FAKE_DIR}/db_rev" 2>/dev/null)" == "rev-base" && "$(cat "${FAKE_DIR}/running")" == "${SHA_A}" ]]; ok "the database is back at the old revision and the old release runs"

new_host migratefail
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
export FAKE_MIGRATE_FAIL="${SHA_B}"
run bash "${SCRIPT}" deploy "${SHA_B}"; [[ ${STATUS} -eq 1 && "$(cat "${FAKE_DIR}/running")" == "${SHA_A}" ]]; ok "a failed migration leaves the previous release running"

new_host firstfail
export FAKE_UNHEALTHY="${SHA_A}"
run bash "${SCRIPT}" deploy "${SHA_A}"; [[ ${STATUS} -eq 1 && "${OUTPUT}" == *"first deploy"* ]]; ok "a failing first deploy is stopped, not left half-running"
[[ ! -f "${FAKE_DIR}/running" && -z "$(state current)" ]]; ok "...and no release is recorded"
unset FAKE_UNHEALTHY FAKE_MIGRATES FAKE_MIGRATE_FAIL

echo "deploy.sh: manual rollback"
new_host rollback
run bash "${SCRIPT}" rollback; [[ ${STATUS} -eq 3 && "${OUTPUT}" == *"no previous release"* ]]; ok "rollback with no history is refused"
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
bash "${SCRIPT}" deploy "${SHA_B}" >/dev/null 2>&1
run bash "${SCRIPT}" rollback; [[ ${STATUS} -eq 0 ]]; ok "rollback to the previous release succeeds"
[[ "$(cat "${FAKE_DIR}/running")" == "${SHA_A}" && "$(state current)" == "${SHA_A}" && -z "$(state previous)" ]]; ok "the previous release runs and is now current"
run bash "${SCRIPT}" rollback; [[ ${STATUS} -eq 3 ]]; ok "a second rollback is refused instead of toggling back"
run bash "${SCRIPT}" deploy "${SHA_C}"; [[ ${STATUS} -eq 0 && "$(state previous)" == "${SHA_A}" ]]; ok "any later SHA can be deployed after a rollback"
run bash "${SCRIPT}" rollback --nonsense; [[ ${STATUS} -eq 2 ]]; ok "an unknown rollback option is rejected"

new_host rollback_schema
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
export FAKE_MIGRATES="${SHA_B}"
bash "${SCRIPT}" deploy "${SHA_B}" >/dev/null 2>&1
unset FAKE_MIGRATES
[[ "$(state schema_changed)" == "1" ]]; ok "a deploy that moved the schema revision is recorded as such"
run bash "${SCRIPT}" rollback --code-only --restore-db
[[ ${STATUS} -eq 2 && "${OUTPUT}" == *"Specify only one rollback mode"* ]]; ok "incompatible rollback modes are rejected"
[[ "$(cat "${FAKE_DIR}/running")" == "${SHA_B}" && "$(events)" != *"restore -- rev: "* ]]; ok "rejecting conflicting modes changes neither release nor database"
run bash "${SCRIPT}" rollback; [[ ${STATUS} -eq 3 && "${OUTPUT}" == *"--restore-db"* && "${OUTPUT}" == *"--code-only"* ]]; ok "rollback after a schema change asks for an explicit choice"
[[ "$(cat "${FAKE_DIR}/running")" == "${SHA_B}" ]]; ok "...and changed nothing"
run bash "${SCRIPT}" rollback --code-only; [[ ${STATUS} -eq 0 && "$(cat "${FAKE_DIR}/running")" == "${SHA_A}" ]]; ok "--code-only runs the previous code"
[[ "$(events)" == *"up-no-migrate ${SHA_A}"* ]]; ok "...without running migrations against the newer schema"

new_host rollback_restore
export DEPLOY_BACKUP_DIR="${HOST}/backup files"
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
export FAKE_MIGRATES="${SHA_B}"
bash "${SCRIPT}" deploy "${SHA_B}" >/dev/null 2>&1
unset FAKE_MIGRATES
[[ -f "$(cat "${DEPLOY_STATE_DIR}/last_backup")" ]]; ok "the stored backup path preserves spaces"
backups_before="$(ls "${DEPLOY_BACKUP_DIR}" | wc -l)"
run bash "${SCRIPT}" rollback --restore-db; [[ ${STATUS} -eq 0 ]]; ok "--restore-db succeeds with a backup directory containing spaces"
[[ "$(events)" == *"restore -- rev: "* && "$(cat "${FAKE_DIR}/running")" == "${SHA_A}" ]]; ok "the dump is restored and the previous release runs"
[[ "$(ls "${DEPLOY_BACKUP_DIR}" | wc -l)" -gt "${backups_before}" ]]; ok "a safety backup of the current database is taken first"

new_host rollback_smoke
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
bash "${SCRIPT}" deploy "${SHA_B}" >/dev/null 2>&1
export FAKE_SMOKE_FAIL="${SHA_A}"
run bash "${SCRIPT}" rollback
[[ ${STATUS} -eq 1 && "${OUTPUT}" == *"smoke test failed"* ]]; ok "a failed post-rollback smoke test returns failure"
[[ "$(cat "${FAKE_DIR}/running")" == "${SHA_A}" && "$(state current)" == "${SHA_A}" ]]; ok "the rolled-back release remains active after a smoke failure"
run bash "${SCRIPT}" history
[[ "${OUTPUT}" == *"rollback ${SHA_A}"* && "${OUTPUT}" == *"rollback-smoke-failed ${SHA_A}"* ]]; ok "history records the rollback and its failed verification"
unset FAKE_SMOKE_FAIL

new_host restorefail
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
export FAKE_MIGRATES="${SHA_B}"
bash "${SCRIPT}" deploy "${SHA_B}" >/dev/null 2>&1
unset FAKE_MIGRATES
export FAKE_RESTORE_FAIL=1
run bash "${SCRIPT}" rollback --restore-db
[[ ${STATUS} -eq 1 && "${OUTPUT}" == *"Database restore failed"* ]]; ok "a failed database restore reports an explicit error"
[[ ! -f "${FAKE_DIR}/running" ]]; ok "web and API remain stopped after a failed database restore"
[[ "$(state current)" == "${SHA_B}" ]]; ok "release state remains unchanged after a failed database restore"

echo "deploy.sh: backups are rotated"
new_host rotation
export DEPLOY_KEEP_BACKUPS=2
mkdir -p "${DEPLOY_BACKUP_DIR}"
for i in 1 2 3 4; do touch -d "2026-01-0${i}" "${DEPLOY_BACKUP_DIR}/skillmatch-2026010${i}T000000Z.sql.gz"; done
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
bash "${SCRIPT}" deploy "${SHA_B}" >/dev/null 2>&1
[[ "$(ls "${DEPLOY_BACKUP_DIR}"/skillmatch-*.sql.gz | wc -l)" == "2" ]]; ok "only the newest backups are kept"
unset DEPLOY_KEEP_BACKUPS

echo "deploy.sh: seed"
new_host seed
run bash "${SCRIPT}" seed; [[ ${STATUS} -eq 3 && "${OUTPUT}" == *"Deploy a release first"* ]]; ok "seed needs a deployed release"
bash "${SCRIPT}" deploy "${SHA_A}" >/dev/null 2>&1
export SKILLMATCH_SEED_DATA_DIR="${WORK}/missing-dataset"
run bash "${SCRIPT}" seed
[[ ${STATUS} -eq 3 && "${OUTPUT}" == *"Synthetic dataset not found"* ]]; ok "seed refuses to run when the default dataset is missing"
unset SKILLMATCH_SEED_DATA_DIR

run bash "${SCRIPT}" seed
[[ ${STATUS} -eq 3 && "${OUTPUT}" == *"skillmatch.cli.seed"* ]]; ok "seed explains when the image has no seed module"
export FAKE_SEED_AVAILABLE=0
run bash "${SCRIPT}" seed
[[ ${STATUS} -eq 0 && "$(events)" == *"seed-run"* ]]; ok "seed runs the command when the image provides it"

expected_dataset="$(cd "${ROOT}/data/synthetic/v1" && pwd)"
[[ "$(cat "${FAKE_DIR}/calls.log")" == *"-v ${expected_dataset}:/data/synthetic/v1:ro"* ]]; ok "seed mounts the v1 dataset read-only"
[[ "$(cat "${FAKE_DIR}/calls.log")" == *"python -m skillmatch.cli.seed --dataset /data/synthetic/v1"* ]]; ok "seed invokes the correct module with the mounted dataset path"
unset FAKE_SEED_AVAILABLE

export SKILLMATCH_SEED_COMMAND="python -m custom_seed"
run bash "${SCRIPT}" seed; [[ ${STATUS} -eq 0 && "$(events)" == *"seed-run"* ]]; ok "a custom seed command is not blocked by the built-in module check"
unset SKILLMATCH_SEED_COMMAND

echo "deploy.sh: only one operation at a time"
new_host lock
mkdir -p "${DEPLOY_STATE_DIR}"
( exec 9>"${DEPLOY_STATE_DIR}/lock"; flock -n 9; sleep 3 ) &
sleep 0.5
run bash "${SCRIPT}" deploy "${SHA_A}"; [[ ${STATUS} -eq 1 && "${OUTPUT}" == *"Another deploy.sh operation"* ]]; ok "a concurrent deploy is refused"
wait

# ------------------------------------------------------------- smoke_test_deployment.sh
echo "smoke_test_deployment.sh"
export PATH="${ORIGINAL_PATH}"
PORT_FILE="${WORK}/port"
python3 - "${PORT_FILE}" "${SHA_A}" <<'PY' &
import json, sys, os
from http.server import BaseHTTPRequestHandler, HTTPServer

port_file, sha = sys.argv[1], sys.argv[2]
INDEX = b'<!doctype html><html><body><div id="root"></div><script type="module" src="/assets/index-abc123.js"></script></body></html>'
MODE = {"value": os.environ.get("STUB_MODE", "good")}

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def send(self, status, body=b"", ctype="application/json", extra=None):
        # `send_response` would add a `Server` header; the real proxy removes it, so the stand-in does too.
        self.send_response_only(status)
        self.send_header("Content-Type", ctype)
        self.send_header("X-Request-ID", "test")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        p = self.path.split("?")[0]
        if p in ("/", "/login", "/docs", "/redoc", "/openapi.json", "/api/v1/openapi.json"):
            return self.send(200, INDEX, "text/html")
        if p == "/health": return self.send(200, b'{"status":"ok"}')
        if p == "/ready": return self.send(200, b'{"status":"ok","checks":{"database":{"status":"ok"}}}')
        if p == "/version": return self.send(200, json.dumps({"environment": "production", "git_sha": sha}).encode())
        if p == "/version.json": return self.send(200, json.dumps({"git_sha": sha}).encode())
        if p == "/assets/index-abc123.js": return self.send(200, b"console.log('hello')", "text/javascript")
        if p.startswith("/api/"): return self.send(401, b'{"code":"authentication_required"}')
        return self.send(404, b"{}")

server = HTTPServer(("127.0.0.1", 0), Handler)
open(port_file, "w").write(str(server.server_port))
server.serve_forever()
PY
SERVER_PID=$!
for _ in $(seq 1 50); do [[ -s "${PORT_FILE}" ]] && break; sleep 0.1; done
BASE="http://127.0.0.1:$(cat "${PORT_FILE}")"

run bash "${SMOKE}" "${BASE}" "${SHA_A}"; [[ ${STATUS} -eq 0 && "${OUTPUT}" == *"Smoke test passed"* ]]; ok "a healthy demo passes"
run bash "${SMOKE}" "${BASE}" "${SHA_B}"; [[ ${STATUS} -eq 1 && "${OUTPUT}" == *"expected ${SHA_B}"* ]]; ok "a demo running another commit fails"
run bash "${SMOKE}" "${BASE}/"; [[ ${STATUS} -eq 0 ]]; ok "a trailing slash is tolerated"
run bash "${SMOKE}" "not-a-url"; [[ ${STATUS} -eq 2 ]]; ok "a malformed URL is a usage error"
run bash "${SMOKE}"; [[ ${STATUS} -eq 2 ]]; ok "no arguments is a usage error"
run bash "${SMOKE}" "http://127.0.0.1:9"; [[ ${STATUS} -eq 1 ]]; ok "an unreachable demo fails"
run bash "${SMOKE}" "${BASE}" "${SHA_A}"; [[ "${OUTPUT}" == *"skip synthetic login"* ]]; ok "...and reported as skipped"

echo
if ((failed > 0)); then
  echo "${failed} of ${total} checks FAILED." >&2
  exit 1
fi
echo "All ${total} checks passed."
