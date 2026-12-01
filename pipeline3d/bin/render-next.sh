#!/usr/bin/env bash
# Render the next prepped 3D episode, end to end, then exit (Rizky 1 Dec 2026: keep rendering until the laptop shuts down).
# Claude restarts this after each run: it reviews the preview, sends it, triggers the cloud prep, runs this again.
#   bash pipeline3d/bin/render-next.sh        -> waits (polls git every 10 min) until a prepped episode exists
# Prints "RENDERED <episode dir>" on success, "FAILED <episode> <step>" on error.
set -u
REPO="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$REPO"
pull() { for i in 1 2 3 4; do timeout 200 git -c core.compression=0 pull -q --rebase --autostash && return 0; sleep 10; done; return 1; }
next() {   # first `prepped` row (queue order = date order) whose episode folder exists and has no assembled MP4
  grep -E '^\| 3d-[0-9a-z]+ \|' state/queue-3d.md | while IFS='|' read -r _ id day slug topic status ep notes; do
    s=$(echo "$status" | xargs); e=$(echo "$ep" | xargs)
    [ "$s" = "prepped" ] || continue
    [ -n "$e" ] && [ -d "$e" ] || continue
    ls "$e"/[A-Z]*.mp4 >/dev/null 2>&1 && continue
    echo "$(basename "$e")"; break
  done
}
while :; do
  pull >/dev/null 2>&1
  EP=$(next)
  [ -n "$EP" ] && break
  echo "$(date '+%H:%M') no prepped episode yet, waiting 10 min"; sleep 600
done
echo "$(date '+%H:%M') rendering $EP"
bash pipeline3d/bin/render.sh "$EP" stills || { echo "FAILED $EP stills"; exit 1; }
bash pipeline3d/bin/render.sh "$EP" final  || { echo "FAILED $EP final"; exit 1; }
N=$(ls episodes/$EP/frames_final | wc -l); F=$(node -e "console.log(require('./episodes/$EP/timeline.json').frames||0)")
[ "$F" -gt 0 ] && [ "$N" -lt "$F" ] && { echo "FAILED $EP final ($N of $F frames)"; exit 1; }
bash pipeline3d/bin/assemble.sh "$EP" || { echo "FAILED $EP assemble"; exit 1; }
echo "RENDERED episodes/$EP"
