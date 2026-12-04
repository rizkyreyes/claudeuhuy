#!/usr/bin/env bash
# Cover heroes for microwave-magnetron-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# falsync.mjs falls back to Nano Banana by itself if the fal.ai balance is out (Rizky 30 Nov 2026).
# Usage: bash episodes/2026-12-23-microwave-magnetron-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a countertop microwave oven shown as a technical cutaway: the cooking cavity open with a glass turntable and a bowl of steaming soup, the side control compartment cut open showing a copper-coiled transformer and a magnetron with silver cooling fins, glowing cyan microwave energy flowing from the magnetron through a metal waveguide into the cavity, the door's perforated metal mesh window glowing softly"
PA="Photoreal premium CGI of $B, a bright modern kitchen counter in morning daylight, warm glow from inside the oven. Vertical 9:16 composition, the microwave big in the middle. $N"
PB="Photoreal premium CGI close-up of the magnetron from inside a microwave oven, cut in half: a glowing orange central filament, a copper ring of small chambers, grey ring magnets above and below, silver cooling fins, cyan energy rings rising from its antenna, dark studio background with rim lights. Vertical 9:16 composition, the magnetron big in the middle. $N"
PC="Photoreal premium CGI of $B, a dark kitchen at night lit only by the warm light inside the microwave and the cyan glow of the waves. Vertical 9:16 composition, the microwave big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
