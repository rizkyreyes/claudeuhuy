#!/usr/bin/env bash
# Cover heroes for ice-dam-never-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-06-ice-dam-never-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="the snowy roof edge of a suburban house cut open like a technical cross-section, showing the shingles, roof deck, warm glowing attic with pink insulation, the outside wall and the roof overhang"
PA="Photoreal premium CGI of $B: a thick ridge of glowing blue ice at the roof edge with long icicles, meltwater pooled behind it seeping under the shingles and dripping down inside the wall, warm orange air rising from the house into the attic, snowy winter night. Vertical 9:16 composition, the ice dam and the leak big in the middle. $N"
PB="Photoreal premium CGI of a house roof in deep snow at dusk seen from the yard: a heavy ridge of ice and huge icicles along the roof edge, with a cross-section cut into the eave showing water trapped behind the ice and leaking into the wall. Vertical 9:16 composition, the icy roof edge big in the middle. $N"
PC="Photoreal premium CGI close-up cross-section of a roof eave: snow on top, a translucent blue ice dam at the edge, a pool of water behind it, water droplets running under the shingles and dripping into soaked insulation, warm attic glow below, cold blue night outside. Vertical 9:16 composition, the ice dam big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
