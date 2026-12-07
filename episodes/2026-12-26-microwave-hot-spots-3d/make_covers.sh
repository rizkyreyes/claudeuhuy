#!/usr/bin/env bash
# Cover heroes for microwave-hot-spots-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (MICROWAVE TURNTABLE) must read at a glance: the whole microwave cut open, the glass turntable + bowl clearly visible.
# Usage: bash episodes/2026-12-26-microwave-hot-spots-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits on the display or keypad, no logos, no brand names, no people, no hands, no faces, no fire, no sparks. Keep the top third of the image dark, calm and empty."
S="a generic black countertop microwave oven with a round glass turntable and a white ceramic bowl of soup on it"
PA="Photoreal premium CGI cutaway of $S in a dark near-black studio, three-quarter view, the top and right side cut away, a floating grid of small glowing red and blue dots hovering just above the plate, the soup glowing red near the rim and blue in the middle, warm amber light inside the cavity, crisp highlights on the glass and metal, the whole microwave large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI view from straight above into $S with the top removed: the round glass turntable with a thin glowing gold circular path line, the bowl pushed toward the edge of the plate, a grid of glowing red and blue dots floating over it, dark surroundings, the microwave interior and plate large in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of $S on a stone kitchen counter at night, the door open and the interior lit warm, glowing cyan wave lines bouncing between the metal walls of the cavity, the bowl on the plate, dark kitchen around it, the whole microwave large and clearly visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
