#!/usr/bin/env bash
# after render.sh final: type frames + mix + composite -> Cap.mp4, short cut, filmstrip
set -euo pipefail; cd "$(dirname "$0")"; . ../../pipeline3d/bin/env.sh
node type/build.mjs >/dev/null; node type/render.mjs frames type_frames 4; python mix.py mix.wav
D=$(node -e 'console.log(require("./timeline.json").duration)')
# loop (31 Dec 2026): the last half second dissolves into the opening shot, so the last frame equals the first; titles fade out, no fade to black
O=$(node -p "($D-0.6).toFixed(4)")
"$FFMPEG" -v error -y -i render.mp4 -framerate 30 -i type_frames/t_%04d.png -i mix.wav -filter_complex "[0:v]fps=30,settb=1/30,split[a][b];[b]trim=end_frame=18,reverse,setpts=N,settb=1/30[r];[a][r]xfade=transition=fade:duration=0.5:offset=$O[x];[1:v]format=rgba,fade=t=out:st=$O:d=0.3:alpha=1[t];[x][t]overlay=format=auto,format=yuv420p[v];[2:a]alimiter=limit=.18:attack=2:release=50:level=0,loudnorm=I=-14:TP=-2:LRA=11,aresample=48000[a]" -map "[v]" -map "[a]" -t "$D" -c:v libx264 -preset slow -crf 16 -c:a aac -b:a 192k -movflags +faststart Cap.mp4
dur_ms Cap.mp4; loudness Cap.mp4
"$FFMPEG" -v error -y -i Cap.mp4 -vf "fps=1/2.5,scale=216:-2,tile=10x3:padding=4" -frames:v 1 previews/filmstrip.png
