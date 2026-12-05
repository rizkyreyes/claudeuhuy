#!/usr/bin/env bash
# Cover heroes for christmas-lights-shunt-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-11-christmas-lights-shunt-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. The named object must be complete, uncropped and instantly recognisable at a glance. The top third of the image is very dark and empty (room for the title); the object sits in the lower two thirds."
B="a string of classic incandescent Christmas mini lights on a dark green wire, several colourful bulbs (red, green, blue, yellow, orange) glowing warm and clearly forming a recognisable light string; the one bulb nearest the camera is big and shown as a technical cutaway with its glass cut in half lengthwise: green plastic base, two copper lead wires, a small glass bead, a tiny broken tungsten filament at the top and a silver shunt coil wrapped around both lead wires glowing bright cyan, the rest of the string still lit"
PA="Photoreal premium CGI of $B, the string draped in a gentle curve across the lower part of the frame in front of a dark, softly blurred Christmas tree, near-black background with warm bokeh. Vertical 9:16. $N"
PB="Photoreal premium CGI of $B, near-black studio background, the light string curving in from the side down to the big cutaway bulb in the lower middle, warm glow from the lit bulbs and a cyan glow from the shunt coil. Vertical 9:16. $N"
PC="Photoreal premium CGI of $B, the light string hanging along a snowy house roof edge at night, dark night sky, snow on the shingles, the big cutaway bulb in the lower middle. Vertical 9:16. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
