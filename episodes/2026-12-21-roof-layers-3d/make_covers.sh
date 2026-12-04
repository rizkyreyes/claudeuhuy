#!/usr/bin/env bash
# Cover heroes for roof-layers-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-21-roof-layers-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="the roof of a small suburban house cut open like a technical cross-section, showing every layer stacked in order: wooden rafters, a plywood deck, a black sticky ice and water shield at the eave, blue-grey underlayment rows overlapping like scales, and dark asphalt shingle rows on top with the nails hidden under the next row glowing faintly gold, rain drops running down the outside"
PA="Photoreal premium CGI of $B, stormy grey sky and light rain, dramatic light. Vertical 9:16 composition, the cut roof edge big in the middle. $N"
PB="Photoreal premium CGI exploded view of $B, each layer floating a little apart above the next, dark studio background with a cool blue rim light and glowing edges. Vertical 9:16 composition, the layer stack big in the middle. $N"
PC="Photoreal premium CGI close-up of $B, where the roof meets a tall wall with bent metal step flashing pieces woven between the shingle rows, golden late-afternoon sun after rain. Vertical 9:16 composition, the cut roof edge and the flashing big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
