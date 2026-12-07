#!/usr/bin/env bash
# Cover heroes for gas-stove-igniter-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (GAS STOVE IGNITER) must read at a glance: the whole range, with the electrode + spark at a burner clearly shown.
# Usage: bash episodes/2026-12-24-gas-stove-igniter-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no faces, no smoke, no fire outside the burners. Keep the top third of the image dark, calm and empty."
S="a generic freestanding stainless-steel gas range (black cooktop with four sealed gas burners under cast-iron grates, four black knobs on the front, an oven door with a dark glass window)"
PA="Photoreal premium CGI cutaway of $S standing in a dark near-black studio, seen three-quarter from the front, the cooktop cut open: at the front-left burner a bright blue-white electric spark jumps from a small white ceramic electrode to the burner cap, thin white wires under the cooktop glowing faint gold, and the oven below cut open showing a flat grey igniter bar glowing bright orange under the oven floor, crisp highlights on the steel, the whole range large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of $S in a dark kitchen at night, seen from slightly above the cooktop, all four burners with small blue-white sparks jumping from their white ceramic electrodes at the same moment, one burner lit with a ring of blue flames, warm rim light on the grates and knobs, the whole range large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI exploded view of $S in the dark: the black cooktop plate and the grates floating above the range, below them four brass gas valves on a pipe, thin white wires running to one small black spark module, white leads rising to four white ceramic electrodes each with a blue-white spark, and the oven igniter bar glowing orange underneath, warm rim light, all parts large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
