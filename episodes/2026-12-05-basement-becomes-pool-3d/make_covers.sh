#!/usr/bin/env bash
# Cover heroes for basement-becomes-pool-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-05-basement-becomes-pool-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a suburban American house cut open like a technical cross-section, showing the concrete basement below ground surrounded by wet brown soil, a black perforated drain pipe in gravel along the bottom of the basement wall, and a round sump pit in the basement floor corner with a pump and a float inside and a white pipe rising from it"
PA="Photoreal premium CGI of $B, the whole basement flooded to the ceiling with glowing turquoise water like an indoor swimming pool, stormy night sky with rain and a lightning flash, dramatic cold rim light. Vertical 9:16 composition, the house and basement big in the middle. $N"
PB="Photoreal premium CGI split image of two identical house cross-sections side by side: on the left $B but the pump is dead and the basement is flooded with turquoise water, red warning glow; on the right the same house with the pump glowing green and a dry clean basement, water flowing up the white pipe out to the lawn. Overcast evening sky. Vertical 9:16 composition, both basements big. $N"
PC="Photoreal premium CGI close-up cutaway of a sump pit in a concrete basement floor, cut in half to show the plastic basin, the submersible pump, the float switch, glowing blue water rising inside, the black perforated drain pipe entering it from the gravel, wet soil around, a white discharge pipe with a check valve going up, warm sunset light through a basement window. Vertical 9:16 composition, the pit big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
