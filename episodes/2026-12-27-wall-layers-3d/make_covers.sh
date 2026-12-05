#!/usr/bin/env bash
# Cover heroes for wall-layers-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (HOUSE WALL) must read at a glance: a whole wall section with every layer visible, stepped like stairs.
# Usage: bash episodes/2026-12-27-wall-layers-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Keep the top third of the image dark, calm and empty."
B="a full-height section of a house exterior wall cut away in steps like a staircase so every layer shows: light gray lap siding, white house wrap, tan OSB sheathing, wood 2x4 studs with pink fiberglass insulation between them, a clear plastic vapor film, and white drywall on the inside, standing on a concrete foundation strip"
PA="Photoreal premium CGI cutaway of $B, dark near-black background, a warm amber glow coming from inside the stud bays, crisp highlights on the siding edges and the wood grain, the whole wall section visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of $B, at the corner of a small house on a lawn in light rain at dusk, blue water drops running down the house wrap behind the siding, warm window light, the whole wall section in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI exploded view of $B, the seven layers floating slightly apart in a dark studio, cool rim light and a warm amber glow between the layers, all layers fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
