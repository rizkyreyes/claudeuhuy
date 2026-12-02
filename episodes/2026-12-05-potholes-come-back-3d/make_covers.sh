#!/usr/bin/env bash
# Cover heroes for potholes-come-back-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-05-potholes-come-back-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a suburban asphalt street cut open like a technical cross-section, showing the dark asphalt layer on top, a thick layer of grey crushed stone below it and brown soil underneath, with a pothole in the asphalt and a hollow, water-soaked gap in the stone under it"
PA="Photoreal premium CGI of $B, a car tire rolling into the pothole, muddy water squirting up out of a crack next to it, glowing cyan water in the gap, winter sunset sky, wet road reflections. Vertical 9:16 composition, the pothole and the cutaway big in the middle. $N"
PB="Photoreal premium CGI of $B, a glowing blue-white ice lens inside the crushed stone pushing the asphalt up into a bump with red glowing cracks, frost on the road, cold blue night with street lights. Vertical 9:16 composition, the cutaway big in the middle. $N"
PC="Photoreal premium CGI of $B, a black cold patch filling the pothole is lifting up and tilting out of the hole, water seeping in at its edges, the stone under it dark and soaked, overcast winter daylight, snow on the curb. Vertical 9:16 composition, the patch and the cutaway big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
