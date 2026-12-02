#!/usr/bin/env bash
# Cover heroes for inside-garbage-truck-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-07-inside-garbage-truck-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a generic white rear-loader garbage truck with no logos, cut open like a technical cross-section to show the hopper at the back, a red packer blade, a bright orange hydraulic ejector wall inside the body and densely packed trash bags squeezed against it"
PA="Photoreal premium CGI of $B, three-quarter view on a quiet suburban street at sunrise, warm golden light, glowing orange hydraulic cylinder. Vertical 9:16 composition, the whole truck cutaway big in the middle. $N"
PB="Photoreal premium CGI of $B, at night under street lights, a small battery inside the compressed trash glowing and throwing sparks, orange fire glow spreading in the packed trash. Vertical 9:16 composition, the cutaway and the glowing spot big in the middle. $N"
PC="Photoreal premium CGI close-up of $B, focusing on the hopper and the red packer blade sweeping a load of trash bags into the body, overcast morning light, wet street. Vertical 9:16 composition, the blade and hopper big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
