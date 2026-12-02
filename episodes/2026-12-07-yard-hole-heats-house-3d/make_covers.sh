#!/usr/bin/env bash
# Cover heroes for yard-hole-heats-house-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-07-yard-hole-heats-house-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a suburban house and its snowy backyard cut open like a technical cross-section, showing the brown soil under the lawn with a long loop of black plastic pipe buried in a trench, connected to a heat pump unit in the basement"
PA="Photoreal premium CGI of $B: the buried pipe loop glowing blue on the way out and warm orange on the way back, warm orange heat rising from the deep soil into the pipes, the house windows glowing warm, snowy winter dusk sky. Vertical 9:16 composition, the house on top and the glowing loop in the soil big in the middle. $N"
PB="Photoreal premium CGI of a house cutaway at night in deep snow: in the basement a heat pump with a glowing red compressor, warm orange air rising through a duct into a cozy living room, glowing pipes leaving the house into the frozen ground of the yard. Vertical 9:16 composition, the heat pump and the warm room big in the middle. $N"
PC="Photoreal premium CGI of a backyard cut open like a cross-section with three narrow vertical boreholes going far down into the earth, glowing U-shaped pipes inside them, a house at the top edge under a clear cold blue winter sky, frost on the lawn. Vertical 9:16 composition, the deep glowing boreholes big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
