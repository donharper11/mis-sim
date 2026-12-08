#!/bin/bash
# MIS Simulation release job (modelled on mis-study/deploy/deploy.sh).
#
# Builds the frontend from the last COMMITTED version (git HEAD, not uncommitted edits),
# publishes it to the relay that serves https://mis-sim.camdani.com, and rebuilds the API
# container when backend code changed since the previous release. Every copy carries
# version.json with the commit it was built from, so drift is detectable.
#
#   deploy/deploy.sh               gate + build + publish HEAD now
#   deploy/deploy.sh --if-changed  publish only if HEAD differs from what is live
#   deploy/deploy.sh --check       report local vs production vs HEAD; exit 1 on drift
#   deploy/deploy.sh --dry-run     show what would be copied to the relay
#
# Serving layout: frontend = /var/www/mis-sim on the relay (nginx, /api/ -> 127.0.0.1:3021);
# API = docker compose service "api" on this host (port 8211, frp tunnel ~/.config/frpc-mis-sim.toml).
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
ECS_HOST="47.86.57.36"; ECS_USER="root"; ECS_PATH="/var/www/mis-sim"; SSH_KEY="/home/ubuntu/.ssh/alibaba2.pem"
SSH=(ssh -i "$SSH_KEY" -o BatchMode=yes -o ConnectTimeout=15 -o StrictHostKeyChecking=accept-new "$ECS_USER@$ECS_HOST")
PUBLIC="https://mis-sim.camdani.com"
DB_BACKUPS="$HOME/backups/mis-sim"
LOCK="/tmp/mis-sim-deploy.lock"
MODE="deploy"; DRY=""
for a in "$@"; do case $a in --if-changed) MODE="if-changed" ;; --check) MODE="check" ;; --dry-run) DRY="--dry-run" ;; *) echo "unknown option $a"; exit 2 ;; esac; done

export PATH="/home/ubuntu/.nvm/versions/node/v22.23.2/bin:$PATH"
exec 9>"$LOCK"; flock -n 9 || { echo "$(date -Is) another deploy is running"; exit 0; }
cd "$REPO"
HEAD=$(git rev-parse --short HEAD)
ver() { python3 -c 'import json,sys; print(json.load(sys.stdin).get("commit",""))' 2>/dev/null || true; }
LOCAL=$(cat frontend/dist/version.json 2>/dev/null | ver || true)
REMOTE=$("${SSH[@]}" "cat $ECS_PATH/version.json 2>/dev/null" | ver || true)

if [ "$MODE" = "check" ]; then
  echo "HEAD=$HEAD local=${LOCAL:-none} production=${REMOTE:-none}"
  [ "$HEAD" = "$LOCAL" ] && [ "$HEAD" = "$REMOTE" ] && { echo "in sync"; exit 0; }
  echo "DRIFT"; exit 1
fi
if [ "$MODE" = "if-changed" ] && [ "$HEAD" = "$LOCAL" ] && [ "$HEAD" = "$REMOTE" ]; then exit 0; fi
if [ -n "$(git status --porcelain -- frontend backend)" ]; then
  echo "note: uncommitted changes in frontend/ or backend/ are NOT deployed (building HEAD $HEAD)"
fi

echo "$(date -Is) releasing $HEAD (local was ${LOCAL:-none}, production was ${REMOTE:-none})"
BUILD=$(mktemp -d /tmp/mis-sim-build.XXXXXX); trap 'rm -rf "$BUILD"' EXIT
git archive HEAD frontend | tar -x -C "$BUILD"
ln -s "$REPO/frontend/node_modules" "$BUILD/frontend/node_modules"
# Gate: a release that fails lint or build never reaches students.
(cd "$BUILD/frontend" && npx eslint src --max-warnings=0 && npx vite build --logLevel warn)
printf '{"commit":"%s","built_at":"%s"}\n' "$HEAD" "$(date -Is)" > "$BUILD/frontend/dist/version.json"

# Backend first, so the new frontend never talks to an older API.
PREV="${REMOTE:-$LOCAL}"
if [ -z "$PREV" ] || ! git cat-file -e "$PREV^{commit}" 2>/dev/null || ! git diff --quiet "$PREV" HEAD -- backend docker-compose.yml; then
  if [ -n "$DRY" ]; then
    echo "dry run: backend would be rebuilt (changed since ${PREV:-unknown})"
  else
    echo "backend changed since ${PREV:-unknown}: backing up database, rebuilding API from HEAD"
    mkdir -p "$DB_BACKUPS"
    docker exec mis-sim-db-1 sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$DB_BACKUPS/mis_sim-$(date +%Y%m%d-%H%M%S)-pre-$HEAD.dump"
    ls -1t "$DB_BACKUPS"/mis_sim-*.dump | tail -n +21 | xargs -r rm
    git archive HEAD backend | tar -x -C "$BUILD"
    docker build -q -t mis-sim-api "$BUILD/backend" >/dev/null
    docker compose -f "$REPO/docker-compose.yml" up -d --no-build api >/dev/null 2>&1
    for _ in $(seq 1 60); do
      [ "$(docker inspect -f '{{.State.Health.Status}}' mis-sim-api-1 2>/dev/null)" = healthy ] && break; sleep 2
    done
    [ "$(docker inspect -f '{{.State.Health.Status}}' mis-sim-api-1)" = healthy ] || { echo "API DID NOT BECOME HEALTHY; frontend not published"; docker logs --tail 30 mis-sim-api-1; exit 1; }
  fi
fi

if [ -z "$DRY" ]; then
  STAMP=$(date +%Y%m%d-%H%M%S)
  "${SSH[@]}" "mkdir -p $ECS_PATH /var/www/backups && if [ -n \"\$(ls -A $ECS_PATH)\" ]; then tar czf /var/www/backups/mis-sim-$STAMP.tgz -C $ECS_PATH . && ls -1t /var/www/backups/mis-sim-*.tgz | tail -n +11 | xargs -r rm; fi"
fi
# index.html last so a visitor never gets a page whose assets are not there yet
rsync -az $DRY --exclude index.html -e "ssh -i $SSH_KEY -o BatchMode=yes" "$BUILD/frontend/dist/" "$ECS_USER@$ECS_HOST:$ECS_PATH/"
rsync -az $DRY --delete -e "ssh -i $SSH_KEY -o BatchMode=yes" "$BUILD/frontend/dist/" "$ECS_USER@$ECS_HOST:$ECS_PATH/"
[ -n "$DRY" ] && { echo "dry run: nothing changed"; exit 0; }
rsync -a --delete "$BUILD/frontend/dist/" "$REPO/frontend/dist/"

NOW_REMOTE=$("${SSH[@]}" "cat $ECS_PATH/version.json" | ver)
NOW_LOCAL=$(cat "$REPO/frontend/dist/version.json" | ver)
CODE=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$PUBLIC/api/health" || true)
PAGE=$(curl -s --max-time 15 "$PUBLIC/version.json" | ver)
echo "$(date -Is) live: local=$NOW_LOCAL production=$NOW_REMOTE public=$PAGE api=$CODE"
[ "$NOW_LOCAL" = "$HEAD" ] && [ "$NOW_REMOTE" = "$HEAD" ] && [ "$CODE" = 200 ] || { echo "VERIFY FAILED"; exit 1; }
