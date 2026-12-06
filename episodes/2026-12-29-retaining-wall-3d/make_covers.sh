#!/usr/bin/env bash
# Cover heroes for retaining-wall-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (RETAINING WALL) must read at a glance: one whole backyard retaining wall with the soil behind it cut open.
# Usage: bash episodes/2026-12-29-retaining-wall-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Keep the top third of the image dark, calm and empty."
B="a chest-high backyard retaining wall holding back a raised lawn, shown as a clean cross-section cutaway so the layers of brown soil behind the wall are visible from the side"
PA="Photoreal premium CGI cutaway of $B: a solid grey concrete wall leaning forward and cracking, a pocket of glowing blue water trapped in the dark wet soil behind it, heavy rain at stormy dusk, the wall large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI cutaway of $B: a stepped concrete block wall leaning slightly back into the hill, a layer of clean grey gravel behind the blocks and a black perforated drain pipe at the base, both lit with a warm amber glow, small blue water drops draining down through the gravel into the pipe, dark near-black studio background, the whole wall fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI split cutaway of two backyard retaining walls side by side after rain: on the left a cracked concrete wall tipping forward with dark waterlogged soil behind it, on the right a stepped block wall standing straight with grey gravel and a perforated pipe behind it glowing warm amber, overcast evening light, both walls fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
