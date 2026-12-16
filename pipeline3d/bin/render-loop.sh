#!/usr/bin/env bash
# Render every prepped episode back to back, independent of Claude (Rizky 5 Dec 2026: keep rendering overnight).
#   bash pipeline3d/bin/render-loop.sh [wait-for-episode]   -> first waits until that episode has its assembled MP4
# After each episode it also builds the cover sheet (previews/covers.png) so Rizky can pick A/B/C.
# A failed episode is retried twice (final renders resume from the last frame), then the loop waits 30 min.
set -u
REPO="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$REPO"
log() { echo "$(date '+%d %b %H:%M') $*"; }
if [ -n "${1:-}" ]; then
  for i in $(seq 1 480); do ls "episodes/$1"/[A-Z]*.mp4 >/dev/null 2>&1 && break; sleep 30; done
  log "waited for $1"
fi
fails=0
while :; do
  OUT=$(bash pipeline3d/bin/render-next.sh 2>&1 | tee >(cat >&2) | tail -1)   # not tee /dev/stderr: on Windows it reopens the log at offset 0 and overwrites it
  case "$OUT" in
    RENDERED*) fails=0; EP=$(basename "${OUT#RENDERED }"); log "done $EP"
      [ -f episodes/$EP/previews/covers.png ] || bash ../remotion/cover.sh "$EP" >/dev/null 2>&1 && log "covers $EP"
      [ -f episodes/$EP/short.json ] && bash pipeline3d/bin/short-cut.sh "$EP" >/dev/null 2>&1 && log "short $EP" ;;   # YT + IG cut (16 Dec)
    *) fails=$((fails+1)); log "fail ($fails): $OUT"
      [ $fails -ge 3 ] && { log "3 fails, waiting 30 min"; sleep 1800; fails=0; } ;;
  esac
  sleep 20
done
