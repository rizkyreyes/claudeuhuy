#!/usr/bin/env bash
# Cover heroes for fire-hydrant-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-13-fire-hydrant-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals, no cars. Leave the top fifth of the image calm and simple."
B="a classic red cast-iron fire hydrant with a yellow bonnet on a snowy sidewalk, shown as a technical cutaway: the ground is sliced open in cross-section beneath it, revealing the layers of frozen soil, a long hollow empty barrel running deep underground with a thin steel stem inside, a glowing blue pool of water held back by a valve at the very bottom next to a buried water main pipe, a pocket of gravel around the base"
PA="Photoreal premium CGI of $B, quiet winter street at blue dawn with soft falling snow and warm street lights, crisp cut faces of the soil layers. Vertical 9:16 composition, the hydrant and its empty barrel big in the middle, the glowing water at the bottom. $N"
PB="Photoreal premium CGI close-up of $B, low dramatic camera at snow level, frost crystals on the soil above a faint glowing line, the hollow inside of the hydrant lit from within, dark studio background with a deep teal rim light. Vertical 9:16 composition, the hydrant big in the middle. $N"
PC="Photoreal premium CGI of $B, the cut-open barrel filled with bright rushing blue water shooting upward toward the outlet, snowy suburban street at golden sunset with long shadows. Vertical 9:16 composition, the hydrant big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
