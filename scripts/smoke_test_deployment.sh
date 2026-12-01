#!/usr/bin/env bash
# Smoke test of a RUNNING SkillMatch demo, from the outside (task P-07).
#
# Usage: scripts/smoke_test_deployment.sh BASE_URL [EXPECTED_SHA]
#
#   BASE_URL       Where the demo answers, without a trailing slash (e.g. https://demo.example.org
#                  or http://127.0.0.1:8080).
#   EXPECTED_SHA   Optional commit the demo must be running; both the API and the web bundle must
#                  report it.
#
# Optional environment (never pass secrets as arguments, they would show up in `ps`):
#   SMOKE_LOGIN_EMAIL, SMOKE_LOGIN_PASSWORD   A synthetic demo account. When both are set the test
#                                             also signs in and reads /auth/me.
#
# It only sends read requests (plus the optional login) and prints no response bodies, so it is
# safe to run against the demo from a laptop or from CI. Needs curl;
# jq is also required when the optional synthetic login is enabled.

set -euo pipefail

if [[ $# -lt 1 || $# -gt 2 ]]; then
  echo "usage: $0 BASE_URL [EXPECTED_SHA]" >&2
  exit 2
fi

base="${1%/}"
expected_sha="${2:-}"
if [[ ! "${base}" =~ ^https?://[^/[:space:]]+(/[^[:space:]]*)?$ ]]; then
  echo "BASE_URL must be an http(s) URL, got '${base}'" >&2
  exit 2
fi
command -v curl >/dev/null 2>&1 || {
  echo "curl is required" >&2
  exit 2
}

if [[ -n "${SMOKE_LOGIN_EMAIL:-}" && -n "${SMOKE_LOGIN_PASSWORD:-}" ]]; then
  command -v jq >/dev/null 2>&1 || {
    echo "jq is required when synthetic login is enabled" >&2
    exit 2
  }
fi

work="$(mktemp -d)"
trap 'rm -rf "${work}"' EXIT
failures=0

pass() { echo "  ok   $*"; }
fail() { echo "  FAIL $*" >&2; failures=$((failures + 1)); }
skip() { echo "  skip $*"; }

# fetch METHOD PATH [extra curl args...] -> sets STATUS, and writes ${work}/headers and ${work}/body.
fetch() {
  local method="$1" path="$2"
  shift 2
  : >"${work}/headers"
  : >"${work}/body"
  : >"${work}/curl_error"
  STATUS="$(curl --silent --show-error --max-time 10 --request "${method}" \
    --dump-header "${work}/headers" --output "${work}/body" \
    --write-out '%{http_code}' "$@" "${base}${path}" 2>"${work}/curl_error" || true)"
  tr -d '\r' <"${work}/headers" >"${work}/headers.clean" 2>/dev/null || : >"${work}/headers.clean"
}

header_present() { grep -iq "^$1:" "${work}/headers.clean"; }
header_matches() { grep -iEq "^$1: *$2" "${work}/headers.clean"; }
json_field() { sed -n "s/.*\"$1\" *: *\"\\([^\"]*\\)\".*/\\1/p" "${work}/body" | head -n 1; }

echo "Smoke test: ${base}${expected_sha:+ (expecting ${expected_sha:0:12})}"

# 1) The single-page app is served, and client-side routes survive a reload.
fetch GET /
if [[ "${STATUS}" == "200" ]] && grep -q 'id="root"' "${work}/body"; then pass "GET / serves the app"; else fail "GET / -> ${STATUS}, no app root (curl: $(cat "${work}/curl_error"))"; fi
index_copy="${work}/index.html"
cp "${work}/body" "${index_copy}"
fetch GET /login
if [[ "${STATUS}" == "200" ]] && grep -q 'id="root"' "${work}/body"; then pass "GET /login falls back to the app"; else fail "GET /login -> ${STATUS}"; fi

# 2) Liveness, readiness and request tracing.
fetch GET /health
if [[ "${STATUS}" == "200" && "$(json_field status)" == "ok" ]]; then pass "GET /health -> ok"; else fail "GET /health -> ${STATUS}"; fi
if header_present X-Request-ID; then pass "responses carry X-Request-ID"; else fail "X-Request-ID header is missing"; fi
fetch GET /ready
if [[ "${STATUS}" == "200" ]] && grep -q '"status" *: *"ok"' "${work}/body"; then pass "GET /ready -> database reachable"; else fail "GET /ready -> ${STATUS} (the API cannot reach its database)"; fi

# 3) Version: the API and the web bundle come from the same commit, and it is the expected one.
fetch GET /version
api_sha="$(json_field git_sha)"
api_env="$(json_field environment)"
if [[ "${STATUS}" == "200" && -n "${api_sha}" && "${api_sha}" != "unknown" ]]; then pass "GET /version -> commit ${api_sha:0:12}"; else fail "GET /version -> ${STATUS}, git_sha '${api_sha}'"; fi
if [[ "${api_env}" == "production" ]]; then pass "environment is production"; else fail "environment is '${api_env}', expected production"; fi
fetch GET /version.json
web_sha="$(json_field git_sha)"
if [[ "${STATUS}" == "200" && "${web_sha}" == "${api_sha}" ]]; then pass "web bundle reports the same commit"; else fail "web reports '${web_sha}' (HTTP ${STATUS}), API reports '${api_sha}'"; fi
if [[ -n "${expected_sha}" ]]; then
  if [[ "${api_sha}" == "${expected_sha}" ]]; then pass "running the expected commit"; else fail "running ${api_sha}, expected ${expected_sha}"; fi
fi

# 4) Interactive docs and the OpenAPI schema are not exposed (they may fall back to the app).
leaked=0
for path in /docs /redoc /openapi.json /api/v1/openapi.json; do
  fetch GET "${path}"
  if grep -qiE '"openapi" *:|swagger-ui|redoc' "${work}/body"; then
    fail "GET ${path} exposes API documentation"
    leaked=1
  fi
done
if ((leaked == 0)); then pass "API documentation is not exposed"; fi

# 5) Browser hardening headers.
fetch GET /
missing=""
header_matches X-Content-Type-Options nosniff || missing+=" X-Content-Type-Options"
header_matches X-Frame-Options DENY || missing+=" X-Frame-Options"
header_present Content-Security-Policy || missing+=" Content-Security-Policy"
header_present Referrer-Policy || missing+=" Referrer-Policy"
if [[ "${base}" == https://* ]]; then
  header_present Strict-Transport-Security || missing+=" Strict-Transport-Security"
fi
if [[ -z "${missing}" ]]; then pass "security headers present"; else fail "missing headers:${missing}"; fi
if header_present Server || header_present X-Powered-By; then fail "the server announces its software (Server / X-Powered-By)"; else pass "no Server / X-Powered-By header"; fi

# 6) Protected endpoints answer 401 without a token.
protected_paths=(
  /api/v1/auth/me
  /api/v1/candidates/me
  /api/v1/companies/me
)
unprotected=""
for path in "${protected_paths[@]}"; do
  fetch GET "${path}"
  [[ "${STATUS}" == "401" ]] || unprotected+=" ${path}(${STATUS})"
done
if [[ -z "${unprotected}" ]]; then pass "protected endpoints require a token"; else fail "not answering 401 without a token:${unprotected}"; fi

# 7) CORS: the demo is same-origin, so a foreign origin must not be allowed.
fetch GET /health -H 'Origin: https://untrusted.example'
if grep -iEq '^access-control-allow-origin: *(\*|https://untrusted\.example)' "${work}/headers.clean"; then
  fail "CORS allows a foreign origin"
else
  pass "CORS does not allow a foreign origin"
fi

# 8) The frontend bundle holds no obvious secret and does not point at a developer machine.
asset="$(grep -oE '/assets/[A-Za-z0-9._-]+\.js' "${index_copy}" | head -n 1 || true)"
if [[ -n "${asset}" ]]; then
  fetch GET "${asset}"
  if [[ "${STATUS}" == "200" ]]; then
    if grep -qE 'gh[pousr]_[A-Za-z0-9]{36,}|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY|sk-[A-Za-z0-9]{32,}' "${work}/body"; then
      fail "the bundle ${asset} contains something that looks like a secret"
    elif grep -qE 'localhost:8000|127\.0\.0\.1:8000' "${work}/body"; then
      fail "the bundle ${asset} is built against a local API URL"
    else
      pass "the bundle has no secret patterns and no local API URL"
    fi
  else
    fail "GET ${asset} -> ${STATUS}"
  fi
else
  fail "no /assets/*.js bundle is referenced by the index page"
fi

# 9) Optional: sign in with a synthetic demo account.
if [[ -n "${SMOKE_LOGIN_EMAIL:-}" && -n "${SMOKE_LOGIN_PASSWORD:-}" ]]; then
  payload="$(jq -cn --arg email "$SMOKE_LOGIN_EMAIL" --arg password "$SMOKE_LOGIN_PASSWORD" '{email:$email,password:$password}')"
  fetch POST /api/v1/auth/login -H 'Content-Type: application/json' --data "${payload}"
  token="$(json_field access_token)"
  if [[ "${STATUS}" == "200" && -n "${token}" ]]; then
    fetch GET /api/v1/auth/me -H "Authorization: Bearer ${token}"
    if [[ "${STATUS}" == "200" ]]; then pass "synthetic account can sign in and read /auth/me"; else fail "/auth/me with a valid token -> ${STATUS}"; fi
  else
    fail "synthetic login -> ${STATUS}"
  fi
  unset payload token
else
  skip "synthetic login (set SMOKE_LOGIN_EMAIL and SMOKE_LOGIN_PASSWORD to include it)"
fi

if ((failures > 0)); then
  echo "Smoke test FAILED (${failures} check(s))." >&2
  exit 1
fi
echo "Smoke test passed."
