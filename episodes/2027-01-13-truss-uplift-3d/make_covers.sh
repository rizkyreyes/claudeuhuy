#!/usr/bin/env bash
# Cover heroes for truss-uplift-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC; this script is only the fal.ai fallback.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# Usage: bash episodes/2027-01-13-truss-uplift-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no faces, no hands, no animals. Keep the top third of the image dark, calm and empty."
# The named thing (CEILING CRACK) must be whole and recognisable: the room corner, the crack where ceiling meets wall, and the roof truss above it.
PA="Photoreal premium CGI cutaway of a small one-story American house at night in winter, snow on the roof, the house cut in half to show the attic with wooden roof trusses gently arched upward and thick insulation, warm amber light glowing in the room below, a dark straight crack opening where the ceiling meets the middle interior wall, a subtle red glow along the crack, dark near-black sky, the whole house section fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI cross-section of one wooden roof truss with metal plates sitting over a room corner, the bottom board glowing warm amber orange, the top boards icy blue with frost and snow on the roof sheathing, the ceiling drywall lifted off the top of the interior wall leaving a clear dark gap, dark near-black studio background, the whole truss and the room corner fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of a cozy living room corner at night with warm amber lamp light, a long straight crack running along the top of the wall where it meets the white ceiling, the ceiling cut away above the crack to reveal a wooden roof truss and fluffy attic insulation, dark near-black background above, the whole corner, crack and truss fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
