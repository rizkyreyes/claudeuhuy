#!/usr/bin/env bash
# Cover heroes for sidewalk-control-joints-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC; this script is only the fal.ai fallback.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (SIDEWALK LINES) must be whole and recognisable: a stretch of concrete sidewalk with its evenly spaced cut lines.
# Usage: bash episodes/2027-01-06-sidewalk-control-joints-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no faces, no animals. Keep the top third of the image dark, calm and empty."
PA="Photoreal premium CGI cutaway of a whole stretch of concrete sidewalk with evenly spaced cut lines, the front cut open like a cake slice showing the concrete slab, a gravel layer and soil below, under one cut line a thin crack glows warm amber running straight down through the slab, dusk light, grass edge behind, the whole sidewalk segment fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of two concrete sidewalk slabs side by side on a dark background: the left one with no cut lines and a jagged glowing red crack wandering across it, the right one with neat cut lines and no visible cracks, warm amber rim light, both slabs whole and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of a whole section of freshly poured concrete sidewalk at dusk, a circular diamond saw blade cutting a straight groove across it, fine concrete dust in warm amber light, earlier cut lines visible along the walk, the whole sidewalk segment visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
