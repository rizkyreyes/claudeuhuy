#!/usr/bin/env bash
# Cover heroes for radiant-floor-heat-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# falsync.mjs falls back to Nano Banana by itself if the fal.ai balance is out (Rizky 30 Nov 2026).
# Usage: bash episodes/2026-12-25-radiant-floor-heat-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no feet, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a technical cutaway of a heated floor: large beige ceramic floor tiles on top, a grey concrete slab under them with red PEX plastic tubing laid in a back-and-forth serpentine loop inside it, the tubes glowing warm orange, soft orange heat waves rising from the tile surface, a blue rigid foam insulation layer under the slab, gravel and soil below"
PA="Photoreal premium CGI of a cozy modern living room on a winter evening, the front part of the floor cut away to show $B, a dark teal sofa and a window with falling snow behind, warm lamp light. Vertical 9:16 composition, the cut floor section big in the lower two thirds. $N"
PB="Photoreal premium CGI dramatic close-up cross-section of $B, the tube circles in the cut concrete face glowing orange with heat spreading into the concrete, dark studio background with warm rim light. Vertical 9:16 composition, the section big in the middle. $N"
PC="Photoreal premium CGI cutaway of a small suburban house at snowy blue dusk, the front wall and ground floor sliced open like an architectural model so you see $B under the whole room glowing orange against the cold snowy yard. Vertical 9:16 composition, the glowing floor big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
