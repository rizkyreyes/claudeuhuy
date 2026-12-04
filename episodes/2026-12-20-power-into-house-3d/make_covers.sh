#!/usr/bin/env bash
# Cover heroes for power-into-house-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-20-power-into-house-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a wooden utility pole with a grey cylindrical pole-top transformer cut open like a technical cross-section showing glowing copper coils, a twisted service drop cable (two insulated wires twisted around one bare wire) sagging to a small suburban house, the wires forming a drip loop under a weatherhead cap on a metal mast, a round electric meter on the house wall"
PA="Photoreal premium CGI of $B, golden sunset sky, the cable glowing faintly gold and cyan as if current flows. Vertical 9:16 composition, the transformer and the cable big in the frame. $N"
PB="Photoreal premium CGI cutaway of a small suburban house at dusk, the front wall cut open to show a grey electrical breaker panel with its door open, two glowing copper bus bars behind the breakers, thick service wires coming down from the electric meter outside, and outside $B. Vertical 9:16 composition, the panel and the meter big in the middle. $N"
PC="Photoreal premium CGI extreme close-up of an open residential electrical breaker panel: a big main breaker at the top, two glowing metal bus bars (one gold, one cyan) behind rows of breakers, thick service wires glowing red entering the top, dramatic dark studio background with a cool rim light. Vertical 9:16 composition, the main breaker and bus bars big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
