#!/usr/bin/env bash
# Cover heroes for tempered-glass-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC; this script is only the fal.ai fallback.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (SHOWER DOOR) must be whole and recognisable: a frameless glass shower door on two chrome hinges.
# Usage: bash episodes/2027-01-05-tempered-glass-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no faces, no animals. Keep the top third of the image dark, calm and empty."
PA="Photoreal premium CGI of a whole frameless glass shower door on two chrome hinges in a dark tiled shower at night, caught at the instant it bursts: the glass breaking into thousands of small glittering blunt pieces that hang in the air in the shape of the door, warm amber light catching the fragments, the whole door outline fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of a whole frameless glass shower door on two chrome hinges floating in a dark studio, the glass shown as an x-ray: a thin cyan glowing outer skin and a red glowing middle layer inside the pane, a tiny glowing gold speck in the middle, amber rim light, the whole door fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of a whole frameless glass shower door in a dark modern bathroom, a small chip on its vertical edge glowing red near a chrome hinge, fine crack lines starting to spread from the chip across the glass, warm amber light, the whole door fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
