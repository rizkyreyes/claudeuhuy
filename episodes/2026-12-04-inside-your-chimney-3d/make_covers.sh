#!/usr/bin/env bash
# Cover heroes for inside-your-chimney-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-04-inside-your-chimney-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a red-brick masonry chimney cut open lengthwise like a technical cutaway, showing a metal chimney cap with a mesh screen on top, a grey concrete crown, a terracotta clay flue liner running down the inside, a metal damper flap and a brick smoke shelf above a fireplace with a burning log fire at the bottom"
PA="Photoreal premium CGI of $B, attached to the side of a snowy suburban American house at night, warm glowing windows, smoke curling from the cap, cold blue moonlight, dramatic rim light. Vertical 9:16 composition, the whole chimney tall and big in the middle. $N"
PB="Photoreal premium CGI split image of two chimney cutaways side by side: on the left $B with the inside of the flue liner coated in thick black tar and bright orange flames roaring up inside it and a red glowing crack, on the right the same chimney clean with a calm fire and a clean terracotta liner glowing softly cyan, dusk sky. Vertical 9:16 composition, both chimneys big. $N"
PC="Photoreal premium CGI close-up of $B, the camera low near the fireplace looking up the cutaway, the damper flap open, warm firelight glowing up the clay liner, sparks rising, dark moody studio background with a deep red sunset gradient. Vertical 9:16 composition, the fireplace and flue big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
