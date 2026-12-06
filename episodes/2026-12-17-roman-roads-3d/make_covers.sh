#!/usr/bin/env bash
# Cover heroes for roman-roads-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (ROMAN ROAD) must read at a glance: a whole length of paved Roman road with its cut-open layered cross-section.
# Usage: bash episodes/2026-12-17-roman-roads-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no soldiers, no hands, no faces, no animals, no modern objects. Keep the top third of the image dark, calm and empty."
B="an ancient Roman road paved with dark polygonal volcanic basalt blocks fitted together like a puzzle, a slightly crowned surface with two worn cart-wheel grooves, long stone kerbs along both edges, built on a raised earth bank with a shallow ditch on each side"
L="the cut face shows the layers clearly: big rounded stones at the bottom, then pale crushed rock mixed with lime, then tan gravel and sand, then the thick basalt blocks on top"
PA="Photoreal premium CGI cutaway of $B, shown as a block of earth cut open like a slice of cake against a dark near-black background; $L, each layer softly glowing warm amber from within, crisp highlights on the stone, the road running back into the darkness, the whole road block large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of $B running perfectly straight across a dry Mediterranean landscape at golden hour toward low hills, umbrella pines and tall cypress trees along it, warm low sunlight; the near end of the road is cut open in a clean cross-section where $L, the side ditches visible; the whole road and its section large and fully visible in the lower two thirds, the sky above calm and darker at the top. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI exploded view of the layers of $B in a dark studio: the layers lifted apart and floating one above the other over the earth bank (big rounded stones, pale crushed rock with lime, tan gravel and sand, then the dark polygonal basalt blocks on top), warm amber rim light and a soft glow between the layers, the whole stack large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
