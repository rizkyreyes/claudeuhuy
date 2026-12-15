#!/usr/bin/env bash
# Cover heroes for cast-iron-drain-rot-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC; this script is only the fal.ai fallback.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (CAST IRON DRAIN) must be whole and recognisable: a length of old black cast iron drain pipe with a bell-end joint, cut open to show the rotted bottom.
# Usage: bash episodes/2027-01-11-cast-iron-drain-rot-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no faces, no animals, no insects. Keep the top third of the image dark, calm and empty."
PA="Photoreal premium CGI cross-section of a buried old black cast iron drain pipe under a concrete floor slab, the pipe cut in half lengthwise: the top half solid and dark, the bottom of the pipe eaten away into an orange crusty rust trench with a ragged hole, brown water dripping through the hole into dark wet soil, warm amber glow from inside the pipe, dark near-black background, the whole pipe length with its bell-end joint fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of a single length of old black cast iron drain pipe with a bell-end joint floating against a dark studio background, a section cut away to show the inside: smooth dark top, thick orange rust scale and a thin rotted groove along the bottom with daylight showing through a hole, warm amber rim light, the whole pipe fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI view down the inside of an old cast iron drain pipe lit by a small bright camera light, the bottom of the pipe rusted into a crusty orange channel that ends in a dark hole, the round pipe wall clearly visible all around, warm amber glow, dark near-black edges. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
