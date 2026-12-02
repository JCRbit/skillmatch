#!/usr/bin/env bash
# Smoke test for the web production image (task P-07).
#
# Usage: scripts/smoke_test_web_image.sh IMAGE [EXPECTED_REVISION]
#
#   IMAGE              Image to test, e.g. skillmatch-web:local (must already exist locally).
#   EXPECTED_REVISION  Optional commit SHA the image must be labelled with and report.
#
# Used by CI (job "Infra") and by the publish workflow, so a pull request and a release run the same
# checks. Needs Docker and curl. It starts one throwaway container with the same hardening flags the
# demo uses (no capabilities, read-only root, no new privileges) and no API behind it.

set -euo pipefail

if [[ $# -lt 1 || $# -gt 2 ]]; then
  echo "usage: $0 IMAGE [EXPECTED_REVISION]" >&2
  exit 2
fi

image="$1"
expected_revision="${2:-}"
container=""
failures=0
work="$(mktemp -d)"

pass() { echo "  ok   $*"; }
fail() { echo "  FAIL $*" >&2; failures=$((failures + 1)); }

cleanup() {
  if [[ -n "${container}" ]]; then
    if ((failures > 0)); then
      echo "--- container logs ---" >&2
      docker logs "${container}" >&2 || true
    fi
    docker rm --force "${container}" >/dev/null 2>&1 || true
  fi
  rm -rf "${work}"
}
trap cleanup EXIT

echo "Smoke test: ${image}"

# 1) Unprivileged user.
uid="$(docker run --rm --entrypoint id "${image}" -u)"
if [[ "${uid}" != "0" ]]; then pass "runs as uid ${uid} (not root)"; else fail "runs as root"; fi

# 2) Traceability: the revision label matches the commit.
revision="$(docker image inspect --format '{{ index .Config.Labels `org.opencontainers.image.revision` }}' "${image}")"
if [[ -z "${revision}" || "${revision}" == "unknown" ]]; then
  fail "label org.opencontainers.image.revision is missing (build with --build-arg GIT_SHA=...)"
elif [[ -n "${expected_revision}" && "${revision}" != "${expected_revision}" ]]; then
  fail "revision label is ${revision}, expected ${expected_revision}"
else
  pass "revision label ${revision}"
fi

# 3) Nothing to build with, nothing to leak: no Node, no sources, no source maps.
if docker run --rm --entrypoint sh "${image}" -c 'command -v node >/dev/null 2>&1 || command -v npm >/dev/null 2>&1 || test -e /srv/src || test -e /srv/package.json || ls /srv/assets/*.map >/dev/null 2>&1'; then
  fail "Node, sources or source maps are present in the image"
else
  pass "no Node, no sources and no source maps in the image"
fi

# 4) Hardened start: same flags as deploy/compose.demo.yaml.
container="$(docker run --detach --publish 127.0.0.1::8080 \
  --cap-drop ALL --security-opt no-new-privileges:true --read-only \
  --tmpfs /tmp --tmpfs /data:uid=10001,gid=10001 --tmpfs /config:uid=10001,gid=10001 \
  --env API_UPSTREAM=127.0.0.1:9 "${image}")"
address="$(docker port "${container}" 8080/tcp)"
address="${address%%$'\n'*}"
base="http://${address}"

up=0
for _ in $(seq 1 30); do
  if curl --fail --silent --max-time 2 --output /dev/null "${base}/"; then
    up=1
    break
  fi
  sleep 1
done
if ((up == 1)); then pass "serves the app with no capabilities and a read-only root"; else fail "did not answer within 30 s"; fi

# 5) The app, the SPA fallback and the version file.
body="$(curl --silent --max-time 3 "${base}/" || true)"
if [[ "${body}" == *'id="root"'* ]]; then pass "GET / serves the app"; else fail "GET / does not contain the app root"; fi
code="$(curl --silent --output /dev/null --write-out '%{http_code}' --max-time 3 "${base}/login" || true)"
if [[ "${code}" == "200" ]]; then pass "GET /login falls back to the app"; else fail "GET /login -> ${code}"; fi
version="$(curl --silent --max-time 3 "${base}/version.json" || true)"
if [[ "${version}" == *'"git_sha"'* && ( -z "${expected_revision}" || "${version}" == *"${expected_revision}"* ) ]]; then
  pass "GET /version.json -> ${version}"
else
  fail "GET /version.json does not report the expected commit: ${version}"
fi

# 6) Hardening headers and no server banner.
curl --silent --max-time 3 --dump-header "${work}/headers" --output /dev/null "${base}/" || true
tr -d '\r' <"${work}/headers" >"${work}/headers.clean"
missing=""
grep -iq '^x-content-type-options: *nosniff' "${work}/headers.clean" || missing+=" X-Content-Type-Options"
grep -iq '^x-frame-options: *deny' "${work}/headers.clean" || missing+=" X-Frame-Options"
grep -iq '^content-security-policy:' "${work}/headers.clean" || missing+=" Content-Security-Policy"
if [[ -z "${missing}" ]]; then pass "security headers present"; else fail "missing headers:${missing}"; fi
if grep -iq '^server:' "${work}/headers.clean"; then fail "the Server header is exposed"; else pass "no Server header"; fi

# 7) Long-lived caching only for fingerprinted assets; the entry page is never cached.
if grep -iq '^cache-control: *no-store' "${work}/headers.clean"; then pass "the entry page is not cached"; else fail "the entry page is cacheable"; fi
asset="$(printf '%s' "${body}" | grep -oE '/assets/[A-Za-z0-9._-]+\.js' | head -n 1 || true)"
if [[ -n "${asset}" ]] && curl --silent --max-time 3 --head "${base}${asset}" | tr -d '\r' | grep -iq '^cache-control:.*immutable'; then
  pass "fingerprinted assets are immutable"
else
  fail "fingerprinted assets are not served as immutable"
fi

# 8) The API is proxied (with no backend behind it the proxy answers 502, not the app's index).
code="$(curl --silent --output /dev/null --write-out '%{http_code}' --max-time 5 "${base}/api/v1/auth/me" || true)"
if [[ "${code}" == "502" || "${code}" == "503" || "${code}" == "504" ]]; then pass "/api is forwarded to the backend (answers ${code} without one)"; else fail "/api/v1/auth/me -> ${code}, expected a proxy error"; fi

# 9) The internal probe answers inside the container only.
if docker exec "${container}" wget -q -O - http://127.0.0.1:8081/healthz | grep -q '^ok$'; then
  pass "internal /healthz answers"
else
  fail "internal /healthz does not answer"
fi
if docker port "${container}" 8081/tcp >/dev/null 2>&1; then
  fail "port 8081 is published"
else
  pass "port 8081 is not published"
fi

if ((failures > 0)); then
  echo "Smoke test FAILED (${failures} check(s))." >&2
  exit 1
fi
echo "Smoke test passed."
