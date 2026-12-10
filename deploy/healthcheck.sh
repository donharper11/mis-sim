#!/bin/bash
# Check the live MIS Sim API. Appends one line to the log. Does not restart anything.
#
# A failure is also sent to syslog as mis-sim-health so `journalctl -t mis-sim-health`
# shows it. There is no external pager: no mail or webhook destination is configured.
set -u

PUBLIC="${MIS_SIM_PUBLIC_HEALTH:-https://mis-sim.camdani.com/api/health}"
LOCAL="${MIS_SIM_LOCAL_HEALTH:-http://127.0.0.1:8211/api/health}"
LOG="${MIS_SIM_HEALTH_LOG:-$HOME/logs/mis-sim-health.log}"
STATUS_FILE="${MIS_SIM_HEALTH_STATUS:-$HOME/logs/mis-sim-health.status}"
CONTAINERS=(mis-sim-api-1 mis-sim-db-1)

mkdir -p "$(dirname "$LOG")" "$(dirname "$STATUS_FILE")"
fail=0
notes=()

note() {
  notes+=("$*")
}

check_http() {
  local name="$1" url="$2" body code payload err
  err=$(mktemp)
  body=$(curl -sS --max-time 15 -w '\n%{http_code}' "$url" 2>"$err") || {
    note "FAIL ${name} unreachable"
    fail=1
    rm -f "$err"
    return
  }
  rm -f "$err"
  code=$(printf '%s\n' "$body" | tail -n 1)
  payload=$(printf '%s\n' "$body" | sed '$d')
  if [ "$code" = "200" ] && printf '%s' "$payload" | grep -q '"status"[[:space:]]*:[[:space:]]*"ok"'; then
    note "OK ${name}"
  else
    note "FAIL ${name} http=${code}"
    fail=1
  fi
}

check_container() {
  local name="$1" health
  health=$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$name" 2>/dev/null || true)
  if [ "$health" = "healthy" ]; then
    note "OK ${name}"
  else
    note "FAIL ${name} health=${health:-missing}"
    fail=1
  fi
}

check_http public "$PUBLIC"
check_http local "$LOCAL"
for container in "${CONTAINERS[@]}"; do
  check_container "$container"
done

summary=$(printf '%s; ' "${notes[@]}")
summary=${summary%; }
line="$(date -Is) ${summary}"
printf '%s\n' "$line" >> "$LOG"
if [ "$fail" -eq 0 ]; then
  printf 'ok %s\n' "$(date -Is)" > "$STATUS_FILE"
  exit 0
fi
printf 'fail %s\n' "$(date -Is)" > "$STATUS_FILE"
if [ "${MIS_SIM_HEALTH_DRILL:-}" != "1" ]; then
  logger -t mis-sim-health -p user.err -- "$line" || true
fi
printf '%s\n' "$line" >&2
exit 1
