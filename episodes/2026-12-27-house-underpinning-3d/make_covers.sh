#!/usr/bin/env bash
# Cover heroes for house-underpinning-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (SINKING HOUSE) must read at a glance: the whole small brick house + its foundation, one corner sunk, steel piers under it.
# Usage: bash episodes/2026-12-27-house-underpinning-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Keep the top third of the image dark, calm and empty."
B="a small one-storey red brick house with a grey roof, shown as a cross-section with the ground cut away beneath it: brown clay soil, a darker firm layer and grey bedrock at the bottom; the left corner of the house has sunk and tilted slightly, a stair-step crack runs through the brick, and three vertical steel tube piers go from steel brackets under the foundation edge straight down to the bedrock"
PA="Photoreal premium CGI cutaway of $B, dark near-black background, a warm amber glow along the steel piers and inside the crack, crisp highlights on the brick and steel, the whole house and the piers visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of $B, on a quiet suburban street at dusk, warm window light, the crack glowing orange, cool blue sky, the whole house and the piers in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of $B, in a dark studio with a cool rim light and a warm amber glow on the steel piers, the soil layers like a museum cutaway, the whole house and the piers fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
