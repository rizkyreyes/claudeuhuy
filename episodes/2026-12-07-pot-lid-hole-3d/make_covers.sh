#!/usr/bin/env bash
# Cover heroes for pot-lid-hole-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-07-pot-lid-hole-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a generic stainless steel cooking pot with a clear tempered glass lid, a steel rim and a black knob, the lid has one small round steam vent hole near its edge"
PA="Photoreal premium CGI cutaway of $B, sitting on a blue gas flame, the pot and lid cut cleanly in half to reveal boiling water, rising bubbles and glowing white-cyan steam pushing up under the glass and streaming out through the small vent hole in a bright jet. Dark modern kitchen at night, warm under-cabinet light, dramatic rim light. Vertical 9:16 composition, the pot big in the middle. $N"
PB="Photoreal premium CGI macro of $B, extreme close-up on the small vent hole with a bright glowing jet of steam shooting out of it, droplets on the glass, the boiling water visible through the lid, golden morning sunlight through a kitchen window, shallow depth of field. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI cutaway of $B with the vent hole plugged, cut in half to show thick white starchy foam climbing the inner walls and spilling over the rim, the lid lifting and tilted, red warning glow on the foam, a blue gas flame below. Moody blue studio with a soft gradient background. Vertical 9:16 composition, the pot big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
