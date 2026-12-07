#!/usr/bin/env bash
# Cover heroes for hot-water-wait-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (HOT WATER PIPE) must read at a glance: the whole pipe from the water heater to the shower, x-rayed.
# Usage: bash episodes/2026-12-25-hot-water-wait-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no faces, no steam clouds. Keep the top third of the image dark, calm and empty."
S="a long household hot water pipe shown as a clear x-ray tube along the inside of a wall, running from a white tank water heater to a tiled shower, the water inside glowing blue where it is cold and red where it is hot"
PA="Photoreal premium CGI cutaway of a slice of a one-storey house against a dark near-black background, seen from the front and slightly above, with $S: the heater at the left lit warm amber, the shower at the right, most of the pipe glowing blue with a red hot section pushing in from the heater end, wooden floor and plaster walls, crisp highlights, the whole run large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of a tiled bathroom at dawn, the wall behind the shower cut away to show $S: blue water falling from the shower head, the pipe in the wall glowing blue and turning red far away toward the water heater seen through a doorway, soft warm window light, the shower and the pipe large and clearly visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of a floating cutaway block of floor and wall in a dark studio holding $S, a small blue circulation pump on the heater outlet, the hot pipe running to a vanity sink, a loop of blue water flowing back in a second cold pipe, a glowing red section near the sink, warm rim light, the whole block large in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
