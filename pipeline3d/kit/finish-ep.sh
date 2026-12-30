#!/usr/bin/env bash
# finish-ep.sh <episode folder>: flicker check + finish.sh, cut list, contact sheet, first/last frame pair, short cut
set -uo pipefail; cd "$(dirname "$0")/../.."; R=$PWD; cd "episodes/$1"; . ../../pipeline3d/bin/env.sh; mkdir -p checks previews; N=$(node -p 'require("./timeline.json").frames')
sed "s/range(1,2[0-9]*)/range(1,$((N+1)))/" ../2027-01-14-wood-stove-secondary-burn-3d/checks/flick.py > checks/flick.py
python ../../pipeline3d/kit/blackflick.py render.mp4   # single jumps of 20 % or more inside a shot = surface touching a haze box (kit/coplanar.py)
python checks/flick.py > checks/flick.txt 2>&1 & bash finish.sh > checks/finish.txt 2>&1; wait; tail -4 checks/flick.txt; tail -4 checks/finish.txt
node -e 'const t=require("./timeline.json");console.log("frames",t.frames,"cuts",t.events.cuts.map(c=>Math.ceil(c*30-1e-4)+1).join(" "))'
V=$(grep -o '[A-Z][a-z]*\.mp4' finish.sh | sort | uniq -c | sort -rn | awk '{print $2}' | head -1); echo "video $V"; "$FFMPEG" -v error -y -i $V -vf "fps=1/1.5,scale=200:-2,tile=13x4:padding=4" -frames:v 1 checks/final.png
"$FFMPEG" -v error -y -i $V -vf "select='eq(n,0)+eq(n,$((N-1)))',scale=360:-2,tile=2x1:padding=6" -fps_mode vfr -frames:v 1 checks/loop.png; cd "$R"; bash pipeline3d/bin/short-cut.sh $1 2>&1 | tail -3
