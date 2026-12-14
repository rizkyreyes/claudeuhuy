#!/usr/bin/env bash
# Cover heroes for tankless-water-heater-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (TANKLESS HEATER) must read at a glance: one whole wall-hung gas tankless water heater, front open.
# Usage: bash episodes/2027-01-04-tankless-water-heater-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Keep the top third of the image dark, calm and empty."
B="a whole wall-hung gas tankless water heater (a slim white rectangular box about the size of a carry-on suitcase, mounted on a wall, a round exhaust vent pipe going up from the top, three pipes below: blue cold-water, yellow gas, red hot-water)"
PA="Photoreal premium CGI cutaway of $B in a dark near-black utility room: the front cover removed so you see a row of blue gas flames glowing under a finned copper coil heat exchanger that glows warm amber, water inside the copper going from blue to orange, crisp highlights on the white case, the whole unit large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI exploded view of $B in a dark studio: the white front cover floating forward, the finned copper coil heat exchanger, the row of blue burner flames, a small fan, a brass gas valve and a green circuit board spread apart along one diagonal with even gaps, every part lit with a warm amber rim glow, the whole assembly fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI cutaway of $B on a basement wall at night, warm work-light: the cover cut away to show the copper coil, one copper tube sliced open in an inset-style magnified bubble beside the unit showing thick crusty white mineral scale choking the inside of the pipe with a red glow, blue flames below, the whole unit large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
