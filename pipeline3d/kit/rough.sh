#!/usr/bin/env bash
# rough.sh <episode folder> [out folder]: low-quality pass of every 3rd frame on the CPU (two Blenders), then checks/pass.png
set -e; cd "$(dirname "$0")/../.."; . pipeline3d/bin/env.sh; cd "$1"; O=checks/${2:-bg2}; mkdir -p $O; N=$(node -p 'require("./timeline.json").frames'); M=$(( (N/6)*3 ))
"$BLENDER" -b -y -P build_scene.py -- --cpu --anim --range 1,$M --step 3 --pct 20 --samples 4 --out $O > checks/animA.txt 2>&1 &
"$BLENDER" -b -y -P build_scene.py -- --cpu --anim --range $((M+1)),$N --step 3 --pct 20 --samples 4 --out $O > checks/animB.txt 2>&1 & wait
python checks/pass.py
