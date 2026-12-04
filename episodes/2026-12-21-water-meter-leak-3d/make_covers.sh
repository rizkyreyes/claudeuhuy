#!/usr/bin/env bash
# Cover heroes for water-meter-leak-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-21-water-meter-leak-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a brass residential water meter cut in half like a technical cross-section: thick brass body with inlet and outlet pipes, inside a round measuring chamber with a tilted black disc wobbling on a ball, glowing blue water flowing through, on top a sealed round dial behind glass with blank white face, rolling black counter wheels without digits and a small bright red triangle"
PA="Photoreal premium CGI of $B, sitting in an open concrete meter box in a green front lawn by the street curb, soft daylight under a blue sky with a suburban house blurred behind. Vertical 9:16 composition, the cut meter big in the middle. $N"
PB="Photoreal premium CGI exploded view of $B, its parts floating slightly apart, two small red-and-blue magnets above and below a metal wall linked by glowing cyan field lines, dark studio background with a warm rim light. Vertical 9:16 composition, the meter big in the middle. $N"
PC="Photoreal premium CGI close-up of $B, the red triangle glowing as a thin trickle of water runs through, mounted on a copper pipe on a concrete basement wall at dusk with warm light. Vertical 9:16 composition, the dial and the cut chamber big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
