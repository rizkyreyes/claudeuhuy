#!/usr/bin/env bash
# Cover heroes for inca-rope-bridge-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (INCA GRASS BRIDGE) must read at a glance: the whole bridge, base to base, over a deep gorge.
# Usage: bash episodes/2026-12-27-inca-rope-bridge-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no flags, no people, no animals, no faces, no steel cables, no metal, no wooden planks deck, no modern bolts. Keep the top third of the image dark, calm and empty."
S="an Inca grass rope suspension bridge (four thick golden cables of braided dry mountain grass forming the floor, two more grass cables as handrails, thin grass cords woven between the handrails and the floor on both sides, the cables tied to old stacked-stone bases on each side of a deep river gorge in the Andes)"
PA="Photoreal premium CGI of $S, seen whole from base to base, sagging in a gentle curve high above a white-water river at the bottom of a steep rocky gorge, late-afternoon light, green-brown grassy slopes, distant snow-capped peaks, one main cable near the front stone base shown in a clean cutaway revealing hundreds of thin cords and ropes braided inside it with a warm amber glow, the whole bridge large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of $S as a floating premium model above a dark near-black studio background, standing on a sliced block of rocky gorge with a thin strip of river at the bottom, one cable pulled out beside it in an exploded view: a tuft of dry grass, a thin twisted cord, a thicker rope, then the full braided cable, warm amber glow inside the fibres, crisp highlights, the whole bridge large in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI looking up from the river at the bottom of a deep Andes gorge at $S high above, dramatic dark storm clouds, warm golden rim light on the grass cables, the gorge walls framing the bridge, the whole bridge from base to base visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
