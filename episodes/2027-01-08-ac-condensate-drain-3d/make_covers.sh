#!/usr/bin/env bash
# Cover heroes for ac-condensate-drain-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC; this script is only the fal.ai fallback.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (AC DRAIN LINE) must be whole and recognisable: the white PVC pipe from the indoor AC unit to the outside wall.
# Usage: bash episodes/2027-01-08-ac-condensate-drain-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no faces, no animals. Keep the top third of the image dark, calm and empty."
PA="Photoreal premium CGI x-ray cutaway of a home air conditioner air handler in a dark attic, the metal cabinet cut open showing a frosty blue glowing A-shaped coil covered in water droplets, water dripping into a drain pan, a white PVC drain pipe with a U-shaped trap running out through the wall, warm amber rim light, the whole unit and pipe fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of a house wall at dusk, a white PVC pipe sticking out above a window dripping water onto the sill, a cutaway through the wall and attic showing the air conditioner unit the pipe comes from, warm amber window glow, the whole pipe run fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of a large clear U-shaped plastic drain pipe on a dark background, clogged with green algae slime and dust at the bottom of the bend, water backed up high in one side, warm amber rim light, the whole pipe fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
