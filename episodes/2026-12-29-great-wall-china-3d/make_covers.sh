#!/usr/bin/env bash
# Cover heroes for great-wall-china-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark top third, warm glow, subject whole in the lower two thirds.
# The named object (GREAT WALL) must read at a glance: a long stretch of the wall over mountain ridges with towers.
# Usage: bash episodes/2026-12-29-great-wall-china-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no Chinese characters, no numbers, no labels, no logos, no flags, no people, no tourists, no animals, no faces, no modern railings, no cable cars. Keep the top third of the image dark, calm and empty."
S="the Great Wall of China (grey fired-brick wall with crenellated parapets and square brick watchtowers, snaking along steep green mountain ridges), with the nearest section cut open like a slice of cake to reveal its inside: a stone foundation at the bottom, a grey brick outer shell, and a core of horizontal layers of yellow-brown rammed earth"
PA="Photoreal premium CGI of $S, golden-hour light, misty valleys, the wall winding away into the distance over several ridges, the cut-open section large in the foreground with the rammed-earth layers glowing warm amber from inside, the whole wall clearly recognisable in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of $S as a floating premium model on a sliced block of mountain above a dark near-black studio background, one watchtower, the section shown as an exploded view (stone foundation, brick shells pulled slightly apart, layered earth core in the middle glowing warm amber), crisp highlights, large in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of $S under a dramatic dark storm sky with rain streaks, low angle looking up the ridge, the wall climbing the mountain to a watchtower, the cut-open section in front glowing warm amber against the cold blue storm light, the whole wall visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
