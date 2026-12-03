#!/usr/bin/env bash
# Cover heroes for heat-pump-winter-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-14-heat-pump-winter-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a residential air-source heat pump outdoor unit standing on a small concrete pad in deep snow beside a house, shown as a technical cutaway with the front panel removed: a large fan on top, a finned coil wrapped around the inside with glowing copper refrigerant tubes, a black compressor, small brass valves, the refrigerant glowing icy blue in the outdoor coil and fiery orange-red in the line going into the house"
PA="Photoreal premium CGI of $B, frost crystals on the fins, falling snow, a cozy lit window of the house, blue winter dusk. Vertical 9:16 composition, the heat pump big in the middle. $N"
PB="Photoreal premium CGI of $B, thick white steam clouds pouring up off the unit during its defrost cycle, the coil half covered in white frost, dark studio background with a deep teal rim light. Vertical 9:16 composition, the heat pump and the steam big in the middle. $N"
PC="Photoreal premium CGI of $B, seen together with a cutaway of the house wall and a warm glowing living room inside, cold blue outside and warm orange inside, golden sunrise light on the snow. Vertical 9:16 composition, the heat pump big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
