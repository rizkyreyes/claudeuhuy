#!/usr/bin/env bash
# Cover heroes for window-weep-holes-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC; this script is only the fal.ai fallback.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (WEEP HOLES) must be shown on a whole, recognisable window: the frame bottom in x-ray with the holes.
# Usage: bash episodes/2027-01-08-window-weep-holes-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no faces, no animals. Keep the top third of the image dark, calm and empty."
PA="Photoreal premium CGI of a whole house window in heavy rain at night, the bottom of the white frame shown as a glowing x-ray cutaway with blue water running through hollow chambers and out of two small drain holes on the outside, warm amber interior glow, the whole window fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of a whole white window on a dark wood-sided house at dusk, thin streams of water running out of small slots at the bottom of the frame, rain drops on the glass, warm amber light inside, the whole window fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI cutaway of a window frame and the wall below it, the drain holes clogged with dirt, water overflowing the frame and running down inside the wall, dark mold spots and rotten wood, warm amber rim light, the whole window fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
