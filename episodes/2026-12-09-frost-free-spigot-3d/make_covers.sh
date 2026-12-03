#!/usr/bin/env bash
# Cover heroes for frost-free-spigot-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-09-frost-free-spigot-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a generic brass frost-free outdoor faucet (sillcock) on the outside wall of a house, the wall cut open like a technical cross-section showing siding, sheathing, pink insulation and drywall, a long brass tube running straight through the wall into the warm heated room inside, a long metal rod inside the tube ending at a rubber washer and valve seat in the warm room, a green garden hose screwed onto the spout outside"
PA="Photoreal premium CGI of $B, side cutaway view, outside on the left in a snowy winter evening with blue cold light, inside on the right a warm orange-lit room, the tube interior glowing gold. Vertical 9:16 composition, the faucet and the whole tube big in the middle. $N"
PB="Photoreal premium CGI of $B, three-quarter view from the snowy yard at night, frost and icicles on the faucet, ice inside the tube glowing cold cyan and a glowing red split in the tube hidden inside the wall. Vertical 9:16 composition, the faucet, hose and split big in the middle. $N"
PC="Photoreal premium CGI close-up of $B, focusing on the valve end inside the warm room where the washer presses against the seat, glowing gold, the empty tube leading back out through the wall to a frosty garden in soft daylight. Vertical 9:16 composition, the valve and tube big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
