#!/usr/bin/env bash
# Cover heroes for sewer-line-roots-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-13-sewer-line-roots-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a front yard shown as a technical cutaway: the lawn and soil are sliced open in cross-section, revealing a tree's root system spreading underground and an old terracotta clay sewer pipe with bell joints running beneath the lawn toward the street, one cracked joint where thin pale tree roots have pushed inside and filled the cut-open pipe with a dense tangled mat of roots"
PA="Photoreal premium CGI of $B, a suburban house at the edge of the frame, bright spring daylight, blue sky, crisp cut faces of the soil layers. Vertical 9:16 composition, the tree above and the root-filled pipe big in the lower middle. $N"
PB="Photoreal premium CGI close-up of $B, low dramatic camera at the cracked joint, glowing warm light inside the pipe showing the root mat, a faint blue moisture haze in the soil around the crack, dark studio background with a deep teal rim light. Vertical 9:16 composition, the pipe and roots big in the middle. $N"
PC="Photoreal premium CGI of $B, the cut-open basement of the house beside it with dark water backing up out of a floor drain, warm golden sunset light over the yard and the tree. Vertical 9:16 composition, the tree and the root-filled pipe big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
