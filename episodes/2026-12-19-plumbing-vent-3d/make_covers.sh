#!/usr/bin/env bash
# Cover heroes for plumbing-vent-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-19-plumbing-vent-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a suburban house cut open like a technical cross-section, showing the bathroom with a sink, its curved P-trap holding blue water, and a toilet, the white drain pipes running down under the floor, and one tall white vent pipe running up through the wall and out of the roof, glowing cyan inside"
PA="Photoreal premium CGI of $B, golden sunrise sky behind the roof, faint green wisps drifting off the top of the vent pipe. Vertical 9:16 composition, the house and the vent pipe big in the middle. $N"
PB="Photoreal premium CGI close-up of a white plumbing vent pipe sticking out of a dark shingle roof, cut open lengthwise like a cutaway, showing the air inside flowing down as glowing blue-white streaks, a dramatic stormy evening sky. Vertical 9:16 composition, the pipe big in the middle. $N"
PC="Photoreal premium CGI of $B, snowy winter evening, warm light inside the bathroom, a little ice on the top of the vent pipe. Vertical 9:16 composition, the house and the vent pipe big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
