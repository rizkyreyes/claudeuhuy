#!/usr/bin/env bash
# Cover heroes for expansion-tank-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-19-expansion-tank-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a home water heater tank next to a small white thermal expansion tank mounted on the copper cold-water pipe, the expansion tank cut open like a technical cross-section: a black rubber diaphragm across the middle, blue water below it, glowing pale-cyan pressurized air above it, a small brass air valve on top"
PA="Photoreal premium CGI of $B, in a clean basement utility corner with warm light. Vertical 9:16 composition, the expansion tank big in the middle. $N"
PB="Photoreal premium CGI extreme close-up of the cut-open thermal expansion tank alone: $B, dramatic dark studio background with a cool blue rim light. Vertical 9:16 composition, the tank big in the middle. $N"
PC="Photoreal premium CGI of $B, the water heater also cut open showing glowing orange hot water and a blue gas flame at the bottom, moody evening basement light. Vertical 9:16 composition, both tanks big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
