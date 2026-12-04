#!/usr/bin/env bash
# Cover heroes for well-pressure-tank-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-16-well-pressure-tank-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a generic blue steel well pressure tank cut in half like a technical cutaway, showing a dark rubber bladder inside filled with glowing blue water and, above it, a space of compressed air shown as tiny glowing white particles, a brass air valve on top, a small grey pressure switch and a round pressure gauge on the copper pipe at its base"
PA="Photoreal premium CGI of $B, standing in a clean concrete basement with warm work light, copper pipes running up the wall, dramatic rim light. Vertical 9:16 composition, the tank big in the middle. $N"
PB="Photoreal premium CGI of $B, beside a cutaway of the ground outside a farmhouse at golden hour, the well casing going down into the earth with a submersible pump at the bottom and a pipe leading to the tank, warm sunset sky. Vertical 9:16 composition, the tank big in the middle. $N"
PC="Photoreal premium CGI extreme close-up of the top half of $B, the bladder bulging upward and squeezing the bright air particles, droplets and glow, deep blue-black studio background with bokeh. Vertical 9:16 composition, the tank cutaway big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
