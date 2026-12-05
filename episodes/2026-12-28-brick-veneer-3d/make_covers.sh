#!/usr/bin/env bash
# Cover heroes for brick-veneer-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (BRICK WALL) must read at a glance: a whole brick wall section on its foundation, cut open at one end to show the wood frame behind it.
# Usage: bash episodes/2026-12-28-brick-veneer-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Keep the top third of the image dark, calm and empty."
B="a full-height section of a red brick house wall standing on a concrete foundation ledge, cut open at one end like a museum cutaway: a single layer of red bricks in front, a narrow empty air gap behind it with thin metal ties crossing it, then white house wrap, wooden sheathing and wooden studs; a dark strip of flashing at the bottom of the gap and small open gaps (weep holes) in the lowest row of bricks with a few water drops coming out"
PA="Photoreal premium CGI cutaway of $B, dark near-black background, a warm amber glow along the air gap and the wooden studs, crisp highlights on the brick and the metal ties, the whole wall section visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of $B, as the corner of a small brick house on a rainy suburban evening, wet bricks glistening, warm window light, the cut-open corner showing the wood frame inside, the whole corner in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of $B, exploded view: the brick layer pulled slightly forward from the wood frame so the gap and the ties are clearly visible, dark studio, cool rim light and a warm amber glow on the wood, everything fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
