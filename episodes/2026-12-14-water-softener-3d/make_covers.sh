#!/usr/bin/env bash
# Cover heroes for water-softener-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-14-water-softener-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a home water softener in a basement shown as a technical cutaway: a tall dark resin tank sliced open to reveal a bed of thousands of tiny glossy amber resin beads with a central riser tube and a control valve on top, next to a wider brine tank sliced open showing a pile of white salt pellets sitting in brine"
PA="Photoreal premium CGI of $B, clean basement with concrete walls, soft warm light, glowing blue water flowing down through the amber beads. Vertical 9:16 composition, both tanks big in the middle. $N"
PB="Photoreal premium CGI extreme macro close-up inside the resin tank of $B: huge glossy amber resin beads like glass marbles, tiny glowing gold particles leaving the beads and glowing white particles sticking to them, dark studio background with a deep teal rim light. Vertical 9:16 composition, the beads big in the middle. $N"
PC="Photoreal premium CGI of $B, the white salt pile glowing softly, golden brine flowing through a thin tube into the resin tank, warm evening light through a small basement window. Vertical 9:16 composition, the salt tank big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
