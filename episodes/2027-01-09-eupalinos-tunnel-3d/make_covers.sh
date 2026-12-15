#!/usr/bin/env bash
# Cover heroes for eupalinos-tunnel-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC; this script is only the fal.ai fallback.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# Usage: bash episodes/2027-01-09-eupalinos-tunnel-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no faces, no animals. Keep the top third of the image dark, calm and empty."
PA="Photoreal premium CGI of a green Mediterranean island mountain cut in half like a diorama, layered rock section visible, a narrow glowing tunnel running straight through the rock, two warm amber lantern glows meeting in the middle of it, dark sea at dusk, the whole mountain fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI inside a narrow ancient rock-cut tunnel, the last thin rock wall breaking apart, warm amber lantern light pouring through the hole, dust in the air, chisel marks on the walls, the whole tunnel opening visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI aerial view of a forested mountain seen as a glowing x-ray map, two golden tunnels coming from opposite sides of the mountain and meeting in the middle with a sharp sideways turn, dark background with a warm amber glow, the whole mountain visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
