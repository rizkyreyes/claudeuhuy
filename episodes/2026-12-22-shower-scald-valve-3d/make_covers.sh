#!/usr/bin/env bash
# Cover heroes for shower-scald-valve-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-21-shower-scald-valve-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a brass shower mixing valve inside a tiled bathroom wall cut open like a technical cross-section: a red-glowing hot copper pipe and a blue-glowing cold copper pipe entering the valve body, the valve cut in half showing a polished metal piston between a red hot chamber and a blue cold chamber, a chrome shower handle and showerhead on the tile"
PA="Photoreal premium CGI of $B, a white modern bathroom with soft daylight, a little steam, water spraying from the showerhead. Vertical 9:16 composition, the cut valve and the two pipes big in the middle. $N"
PB="Photoreal premium CGI exploded view of $B, the valve parts floating slightly apart, dark studio background with warm and cool rim lights and glowing edges. Vertical 9:16 composition, the valve and the piston big in the middle. $N"
PC="Photoreal premium CGI close-up of $B, dark slate tiles at night, warm light, droplets on the tile. Vertical 9:16 composition, the cut valve and the handle big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
