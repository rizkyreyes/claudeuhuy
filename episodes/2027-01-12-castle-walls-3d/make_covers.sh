#!/usr/bin/env bash
# Cover heroes for castle-walls-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC; this script is only the fal.ai fallback.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (CASTLE WALLS) must be whole and recognisable: a complete medieval stone castle with curtain walls and towers.
# Usage: bash episodes/2027-01-12-castle-walls-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no flags, no coats of arms, no people, no soldiers, no faces, no hands, no animals. Keep the top third of the image dark, calm and empty."
PA="Photoreal premium CGI of a complete medieval stone castle on a low hill at dusk: high grey curtain walls with battlements, round towers sticking out from the wall, a gatehouse with an iron portcullis, a water-filled moat around it. One section of the curtain wall is cut away like an architectural cross-section, revealing a thick core of rough rubble and lime mortar between two faces of neatly cut stone, glowing with warm amber light from inside. Dark moody sky, crisp stone texture, the whole castle fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI cross-section of the ground under a tall square stone castle tower at night: below the tower's corner a narrow tunnel held up by wooden timber props, the props burning with bright orange fire, smoke curling, the stone corner above starting to crack, the rest of the castle wall and a round tower beside it fully visible, warm amber and orange glow against a near-black background, the whole tower fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI aerial view of a complete medieval stone castle surrounded by a wide water-filled moat on a stormy afternoon: thick curtain walls with battlements, six round towers sticking out from the walls, a gatehouse with a raised iron portcullis and a wooden bridge over the moat, green fields, dramatic storm clouds with a break of warm sunlight lighting the stone, the whole castle and moat fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
