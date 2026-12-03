#!/usr/bin/env bash
# Cover heroes for christmas-lights-shunt-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-11-christmas-lights-shunt-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="one giant classic incandescent Christmas mini light bulb shown as a technical cutaway, the glass envelope cut in half lengthwise: a green plastic base, two thin copper lead wires rising inside, a small white glass bead holding them, a tiny coiled tungsten filament across the top of the two wires, and just below the filament a few turns of silver shunt wire wrapped around both lead wires with a thin amber insulating coating; the shunt coil glows bright cyan as electricity flows through it, while the filament above it is broken in the middle"
PA="Photoreal premium CGI of $B, standing big and centred in front of a softly blurred decorated Christmas tree in a cozy living room at night, warm bokeh of colourful mini lights behind, dramatic warm key light on the glass. Vertical 9:16 composition, the bulb big in the middle. $N"
PB="Photoreal premium CGI extreme close-up of $B, low angle, the glowing cyan shunt coil and the broken filament filling the middle of the frame, tiny orange sparks, dark studio background with deep blue rim light and reflections in the glass. Vertical 9:16 composition, the coil big in the middle. $N"
PC="Photoreal premium CGI of $B, the giant bulb standing in fresh snow outdoors at blue hour, a snowy house roofline with a string of warm colourful Christmas lights blurred behind, soft falling snow, cold blue sky, the cyan coil as the one bright focus. Vertical 9:16 composition, the bulb big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
