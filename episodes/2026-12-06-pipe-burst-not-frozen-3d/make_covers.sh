#!/usr/bin/env bash
# Cover heroes for pipe-burst-not-frozen-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-06-pipe-burst-not-frozen-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="the outside wall of a house cut open like a technical cross-section, showing wooden studs, pink insulation and a horizontal copper water pipe running through the wall"
PA="Photoreal premium CGI of $B: on the left a glowing blue-white ice plug inside the cutaway pipe, and a few feet to the right the copper pipe split open on top with a jet of water spraying into the wall cavity, the water between them glowing red-hot with pressure, snowy winter night outside a small window, moonlight. Vertical 9:16 composition, the pipe, the ice and the split big in the middle. $N"
PB="Photoreal premium CGI of $B, seen from a low three-quarter angle along the pipe: the near end frozen solid with frost and glowing ice, the far end burst open and spraying water that soaks the insulation, frozen snowy backyard and a cold blue dawn sky behind the house. Vertical 9:16 composition, the burst pipe big and sharp in the middle. $N"
PC="Photoreal premium CGI close-up of a cutaway copper water pipe inside a wall: a split in the pipe with a thin seal of white ice in the crack, glowing red pressure inside the pipe, frost crystals on the copper, warm kitchen light from the room side and dark winter night behind. Vertical 9:16 composition, the split pipe big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
