#!/usr/bin/env bash
# Cover heroes for roman-sewer-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (ROMAN SEWER) must read at a glance: the whole vaulted stone drain with water, under an ancient street.
# Usage: bash episodes/2026-12-19-roman-sewer-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals, no modern objects. Keep the top third of the image dark, calm and empty."
S="the great sewer of ancient Rome: a large arched tunnel built of big wedge-shaped stone blocks forming a semicircular vault over straight stone walls, a channel of clear water flowing along its floor"
PA="Photoreal premium CGI cutaway of $S, shown inside a block of earth cut open like a slice of cake against a dark near-black background, an ancient paved Roman street with two small plastered buildings with terracotta roofs on top of the block, the water glowing cyan with a warm amber light along the stone arch, crisp highlights on the stones, the tunnel running back into the darkness, the whole block large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of an ancient Roman street at sunset with columns and terracotta roofs; the ground in the foreground is cut away in a clean cross-section revealing $S underneath, the water flowing toward a river at the side, warm low sunlight, the street and the tunnel large and fully visible in the lower two thirds, the sky darker at the top. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI view down the inside of $S, warm lantern light on the arch stones, the water glowing softly cyan as it runs away into darkness, a small empty flat wooden boat with a lit lantern on a pole floating in the channel, the whole arched tunnel shape clearly visible in the lower two thirds, deep shadow at the top. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
