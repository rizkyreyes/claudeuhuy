#!/usr/bin/env bash
# Cover heroes for french-drain-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-21-french-drain-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a house foundation cut open like a technical cross-section next to a trench of grey washed gravel wrapped in dark filter fabric, a black perforated drain pipe at the bottom of the trench beside the concrete footing with glowing blue water rising into it from below, brown soil layers around, the basement inside dry"
PA="Photoreal premium CGI of $B, heavy rain falling on the green lawn above, moody grey storm sky, dramatic light. Vertical 9:16 composition, the gravel trench and the pipe big in the middle. $N"
PB="Photoreal premium CGI close-up of $B, the cut pipe end facing the camera showing water streaming in through holes on its underside, dark studio background with a cool blue rim light and glowing edges. Vertical 9:16 composition, the pipe and the gravel big in the middle. $N"
PC="Photoreal premium CGI of $B, golden late-afternoon sun after rain, wet grass, a suburban house above the cut. Vertical 9:16 composition, the trench and the dry basement wall big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
