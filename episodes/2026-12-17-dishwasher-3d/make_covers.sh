#!/usr/bin/env bash
# Cover heroes for dishwasher-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-17-dishwasher-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no control panel markings, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a generic stainless steel built-in dishwasher with its front cut away like a technical cutaway, showing white plates in the lower rack and cups in the upper rack, spinning grey spray arms shooting glowing cyan water jets upward, a small glowing pool of water and a round mesh filter in the sump at the bottom, a heating element ring glowing orange on the tub floor"
PA="Photoreal premium CGI of $B, built in under a dark stone kitchen counter between white cabinets, warm evening kitchen light, dramatic rim light. Vertical 9:16 composition, the dishwasher big in the middle. $N"
PB="Photoreal premium CGI of $B, standing alone on a reflective floor in a dark blue studio with cyan rim light and fine water mist in the air, high-tech look. Vertical 9:16 composition, the dishwasher big in the middle. $N"
PC="Photoreal premium CGI close-up of the lower half of $B: the spray arm spinning with sideways jets, the round mesh filter in the sump clogged with brown food bits, water droplets frozen in the air, cool daylight from a kitchen window. Vertical 9:16 composition, the cutaway big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
