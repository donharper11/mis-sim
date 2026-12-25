#!/bin/bash
# Check the live MIS Sim API and containers every 5 minutes.
#
# - Appends one summary line to $LOG and writes ok/fail to $STATUS_FILE.
# - On failure, auto-restarts the affected mis-sim API/database container once,
#   waits for health, and rechecks (set MIS_SIM_HEALTH_RESTART=0 to disable).
# - Delivers failure/recovery alerts by webhook and/or SMTP email when configured
#   (see deploy/alert.env.example / ~/.config/mis-sim/alert.env).
# - Also writes failures to syslog tag `mis-sim-health`.
# - MIS_SIM_HEALTH_DRILL=1 suppresses syslog, restarts and external alerts.
set -u

PUBLIC="${MIS_SIM_PUBLIC_HEALTH:-https://mis-sim.camdani.com/api/health}"
LOCAL="${MIS_SIM_LOCAL_HEALTH:-http://127.0.0.1:8211/api/health}"
LOG="${MIS_SIM_HEALTH_LOG:-$HOME/logs/mis-sim-health.log}"
STATUS_FILE="${MIS_SIM_HEALTH_STATUS:-$HOME/logs/mis-sim-health.status}"
ALERT_STATE="${MIS_SIM_HEALTH_ALERT_STATE:-$HOME/logs/mis-sim-health.alert-state}"
API_CONTAINER="${MIS_SIM_HEALTH_API_CONTAINER:-mis-sim-api-1}"
DB_CONTAINER="${MIS_SIM_HEALTH_DB_CONTAINER:-mis-sim-db-1}"
CONTAINERS=("$API_CONTAINER" "$DB_CONTAINER")
RESTART_MODE="${MIS_SIM_HEALTH_RESTART:-1}"
DRILL="${MIS_SIM_HEALTH_DRILL:-}"
REALERT_SECONDS="${MIS_SIM_REALERT_SECONDS:-21600}"
ALERT_ENV="${MIS_SIM_ALERT_ENV:-$HOME/.config/mis-sim/alert.env}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

mkdir -p "$(dirname "$LOG")" "$(dirname "$STATUS_FILE")" "$(dirname "$ALERT_STATE")"

alert_setting() {
  local key="$1" value
  value=$(printenv "$key" 2>/dev/null || true)
  if [ -n "$value" ]; then
    printf '%s' "$value"
    return
  fi
  if [ -f "$ALERT_ENV" ]; then
    sed -n "s/^[[:space:]]*${key}[[:space:]]*=[[:space:]]*//p" "$ALERT_ENV" \
      | tail -n 1 | sed -e 's/^["'\'']//' -e 's/["'\'']$//'
  fi
}

ALERT_WEBHOOK="$(alert_setting MIS_SIM_ALERT_WEBHOOK_URL)"
ALERT_EMAIL="$(alert_setting MIS_SIM_ALERT_EMAIL_TO)"
failure_count=0
fail=0
notes=()
restart_targets=()
local_failed=0

note() {
  notes+=("$*")
}

queue_restart() {
  local candidate="$1" existing
  for existing in "${restart_targets[@]}"; do
    [ "$existing" = "$candidate" ] && return 0
  done
  restart_targets+=("$candidate")
}

check_http() {
  local name="$1" url="$2" body code payload err
  err=$(mktemp)
  body=$(curl -sS --max-time 15 -w '\n%{http_code}' "$url" 2>"$err") || {
    note "FAIL ${name} unreachable"
    fail=1
    failure_count=$((failure_count + 1))
    if [ "$name" = "local" ]; then local_failed=1; fi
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
    failure_count=$((failure_count + 1))
    if [ "$name" = "local" ]; then local_failed=1; fi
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
    failure_count=$((failure_count + 1))
    queue_restart "$name"
  fi
}

run_checks() {
  fail=0
  failure_count=0
  notes=()
  restart_targets=()
  local_failed=0
  check_http public "$PUBLIC"
  check_http local "$LOCAL"
  local container
  for container in "${CONTAINERS[@]}"; do
    check_container "$container"
  done
  if [ "$local_failed" -eq 1 ]; then
    queue_restart "$API_CONTAINER"
  fi
}

send_alert() {
  local kind="$1" subject="$2" body="$3" sent=0 payload
  [ "$DRILL" = "1" ] && return 0
  if [ -n "$ALERT_WEBHOOK" ]; then
    payload=$(jq -nc --arg service "mis-sim" --arg kind "$kind" --arg subject "$subject" \
      --arg body "$body" --arg time "$(date -Is)" \
      '{service:$service,kind:$kind,subject:$subject,body:$body,time:$time}' 2>/dev/null || true)
    if [ -n "$payload" ] && curl -fsS --max-time 10 -H 'Content-Type: application/json' \
      -X POST -d "$payload" "$ALERT_WEBHOOK" >/dev/null 2>&1; then
      printf '%s ALERT webhook sent: %s\n' "$(date -Is)" "$kind" >> "$LOG"
      sent=1
    else
      printf '%s ALERT webhook failed: %s\n' "$(date -Is)" "$kind" >> "$LOG"
    fi
  fi
  if [ -n "$ALERT_EMAIL" ]; then
    if python3 "$SCRIPT_DIR/send_alert.py" --to "$ALERT_EMAIL" --subject "$subject" \
      --body "$body" --env-file "$ALERT_ENV" >/dev/null 2>&1; then
      printf '%s ALERT email sent: %s\n' "$(date -Is)" "$kind" >> "$LOG"
      sent=1
    else
      printf '%s ALERT email failed: %s\n' "$(date -Is)" "$kind" >> "$LOG"
    fi
  fi
  if [ "$sent" -eq 0 ] && [ -z "$ALERT_WEBHOOK" ] && [ -z "$ALERT_EMAIL" ]; then
    printf '%s ALERT not configured (set webhook URL or alert email recipient)\n' "$(date -Is)" >> "$LOG"
  fi
}

read_alert_state() {
  previous_status=""
  last_alert_epoch=0
  if [ -f "$ALERT_STATE" ]; then
    {
      IFS= read -r previous_status || true
      IFS= read -r last_alert_epoch || true
    } < "$ALERT_STATE"
  fi
  case "$last_alert_epoch" in
    ''|*[!0-9]*) last_alert_epoch=0 ;;
  esac
}

write_alert_state() {
  printf '%s\n%s\n' "$1" "$2" > "$ALERT_STATE"
}

run_checks
initial_summary=$(printf '%s; ' "${notes[@]}")
initial_summary=${initial_summary%; }
restarted=0

if [ "$fail" -eq 1 ] && [ "$RESTART_MODE" = "1" ] && [ "$DRILL" != "1" ] && [ "${#restart_targets[@]}" -gt 0 ]; then
  # Restart the database before the API when both are affected.
  while IFS= read -r container; do
    [ -z "$container" ] && continue
    if docker restart "$container" >/dev/null 2>&1; then
      restarted=1
      printf '%s RESTART %s\n' "$(date -Is)" "$container" >> "$LOG"
    else
      printf '%s RESTART_FAILED %s\n' "$(date -Is)" "$container" >> "$LOG"
    fi
    if [ "$container" = "$DB_CONTAINER" ]; then
      sleep 5
    fi
  done < <(printf '%s\n' "${restart_targets[@]}" | sort -r)
  if [ "$restarted" -eq 1 ]; then
    sleep 15
    run_checks
  fi
fi

summary=$(printf '%s; ' "${notes[@]}")
summary=${summary%; }
now_display=$(date -Is)
now_epoch=$(date +%s)
if [ "$restarted" -eq 1 ]; then
  line="${now_display} ${summary} [auto-restart after: ${initial_summary}]"
else
  line="${now_display} ${summary}"
fi
printf '%s\n' "$line" >> "$LOG"

read_alert_state
if [ "$fail" -eq 0 ]; then
  printf 'ok %s\n' "$now_display" > "$STATUS_FILE"
  if [ "$DRILL" != "1" ]; then
    if [ "$previous_status" = "fail" ]; then
      send_alert "recovered" "[mis-sim] Health recovered" "$line"
      write_alert_state "ok" "$now_epoch"
    elif [ "$restarted" -eq 1 ]; then
      send_alert "recovered" "[mis-sim] Health recovered after auto-restart" "$line"
      write_alert_state "ok" "$now_epoch"
    elif [ -z "$previous_status" ]; then
      write_alert_state "ok" "$now_epoch"
    fi
  fi
  exit 0
fi

printf 'fail %s\n' "$now_display" > "$STATUS_FILE"
if [ "$DRILL" != "1" ]; then
  logger -t mis-sim-health -p user.err -- "$line" || true
  if [ "$previous_status" != "fail" ] || [ $((now_epoch - last_alert_epoch)) -ge "$REALERT_SECONDS" ]; then
    send_alert "fail" "[mis-sim] Health check failed" "$line"
    write_alert_state "fail" "$now_epoch"
  fi
fi
printf '%s\n' "$line" >&2
exit 1
