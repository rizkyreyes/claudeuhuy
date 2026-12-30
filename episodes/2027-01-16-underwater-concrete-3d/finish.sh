#!/usr/bin/env bash
# after render.sh final: type frames + mix + composite -> Concrete.mp4, short cut, filmstrip
set -euo pipefail; cd "$(dirname "$0")"; . ../../pipeline3d/bin/env.sh
node type/build.mjs >/dev/null; node type/render.mjs frames type_frames 4; python mix.py mix.wav
D=$(node -e 'console.log(require("./timeline.json").duration)')
"$FFMPEG" -v error -y -i render.mp4 -framerate 30 -i type_frames/t_%04d.png -i mix.wav -filter_complex "[0:v][1:v]overlay=format=auto,fade=t=out:st=$(node -p "($D-0.7).toFixed(2)"):d=0.7,format=yuv420p[v];[2:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]" -map "[v]" -map "[a]" -t "$D" -c:v libx264 -preset slow -crf 16 -c:a aac -b:a 192k -movflags +faststart Concrete.mp4
dur_ms Concrete.mp4; loudness Concrete.mp4
"$FFMPEG" -v error -y -i Concrete.mp4 -vf "fps=1/2.5,scale=216:-2,tile=10x3:padding=4" -frames:v 1 previews/filmstrip.png
