#!/usr/bin/env bash
# Cover heroes for three-way-switch-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-18-three-way-switch-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="two generic white wall light switches on a house wall that is cut away like a technical cross-section, showing the blue plastic switch boxes, wooden studs and the cables inside the wall: a black and a red wire running between the two switches glowing with golden current, and one wall light between them glowing warm"
PA="Photoreal premium CGI of $B, a cozy hallway at night with a staircase going up on one side, dramatic warm and cyan rim light. Vertical 9:16 composition, the cutaway wall big in the middle. $N"
PB="Photoreal premium CGI close-up of one generic three-way wall switch cut in half like a technical cutaway, showing its insides: a copper lever pivoting on a dark screw between two brass screws, a black and a red wire attached, golden current flowing through the lever, floating in front of a sunlit modern hallway. Vertical 9:16 composition, the switch big in the middle. $N"
PC="Photoreal premium CGI of $B, seen from below at a dramatic angle, a stormy blue evening outside a big window, the glowing wires bright against the dark studs. Vertical 9:16 composition, the wall and both switches big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
