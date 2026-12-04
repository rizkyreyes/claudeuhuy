#!/usr/bin/env bash
# Cover heroes for ice-maker-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-17-ice-maker-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a generic refrigerator freezer ice maker shown as a technical cutaway: a curved aluminum mold tray full of crescent-shaped ice cubes, a row of black plastic ejector fingers on a shaft above it, a heating element glowing orange underneath the tray, a white control head at one end, a thin metal wire shut-off arm hanging down into a clear bin piled with crescent ice cubes, frost on the freezer walls"
PA="Photoreal premium CGI of $B, inside an open freezer compartment with cold blue light and drifting frosty mist, dramatic rim light. Vertical 9:16 composition, the ice maker big in the upper middle, the bin below. $N"
PB="Photoreal premium CGI of $B, floating in a dark navy studio with icy cyan rim light and sparkling ice crystals in the air, high-tech look. Vertical 9:16 composition, the ice maker big in the middle. $N"
PC="Photoreal premium CGI extreme close-up of the curved mold of $B, one crescent ice cube being lifted up and over the edge by a plastic finger, droplets and frost sparkling, warm orange glow from below mixing with cold blue light. Vertical 9:16 composition, the mold big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
