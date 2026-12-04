#!/usr/bin/env bash
# Cover heroes for circuit-breaker-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-16-circuit-breaker-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a generic dark grey residential circuit breaker cut in half like a technical cutaway, showing its insides: a curved two-layer bimetal strip glowing red-orange hot, a copper coil around a steel plunger, a stack of steel arc chute plates, a pair of silver contacts, a small spring and latch, and the black toggle handle on top"
PA="Photoreal premium CGI of $B, floating in front of an open home electrical panel in a dim garage, a bright blue-white electric arc jumping between the open contacts, sparks flying, dramatic rim light. Vertical 9:16 composition, the breaker big in the middle. $N"
PB="Photoreal premium CGI of $B, standing on a wooden floor next to a glowing orange portable space heater in a cozy living room at night, warm lamp light, the cutaway glowing from inside. Vertical 9:16 composition, the breaker big in the middle. $N"
PC="Photoreal premium CGI extreme close-up of the inside of $B, the bimetal strip glowing red hot and bending, tiny golden current particles streaming along the copper parts, deep blue-black studio background with bokeh. Vertical 9:16 composition, the strip and contacts big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
