#!/usr/bin/env bash
# Cover heroes for co-alarm-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-15-co-alarm-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a generic round white carbon monoxide alarm cut in half like a technical cutaway, showing a green circuit board, a small silver cylindrical sensor cell sliced open with glowing layers inside (white porous membrane, dark electrode, glowing amber liquid electrolyte, second electrode), a thin copper wire glowing gold with tiny bright electron dots, a brass horn disc and a small black chip"
PA="Photoreal premium CGI of $B, floating above a dark studio table, faint pink translucent gas wisps drifting into the cutaway, dramatic teal rim light. Vertical 9:16 composition, the alarm big in the middle. $N"
PB="Photoreal premium CGI of $B, mounted on a hallway wall at night next to an open bedroom door, soft warm lamp light from the bedroom and a faint pink haze of gas in the hallway, the alarm's red light glowing. Vertical 9:16 composition, the alarm big in the middle. $N"
PC="Photoreal premium CGI extreme close-up of the sliced electrochemical sensor cell from $B, the layers huge and glowing, small molecules of red and black spheres entering through a tiny hole at the top, golden electrons streaming out along the wire, deep blue-black background with bokeh. Vertical 9:16 composition, the sensor cell big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
