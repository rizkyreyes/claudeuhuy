#!/usr/bin/env bash
# contact sheet of every still in a folder: sheet.sh <dir> <cols>
. "$(dirname "$0")/../../pipeline3d/bin/env.sh"; cd "$1"; N=$(ls still_*.png | wc -l); C=${2:-6}; R=$(( (N+C-1)/C ))
ls still_*.png | sed "s/.*/file '&'/" > l.txt
"$FFMPEG" -v error -y -f concat -safe 0 -i l.txt -vf "scale=300:-2,tile=${C}x${R}:padding=4" -frames:v 1 sheet.png; echo "$N stills"
