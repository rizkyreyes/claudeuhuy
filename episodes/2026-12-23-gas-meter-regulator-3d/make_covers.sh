#!/usr/bin/env bash
# Cover heroes for gas-meter-regulator-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# falsync.mjs falls back to Nano Banana by itself if the fal.ai balance is out (Rizky 30 Nov 2026).
# Usage: bash episodes/2026-12-23-gas-meter-regulator-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a residential natural gas meter set on the outside wall of a house, shown as a technical cutaway: a grey steel riser pipe coming up out of the ground, a domed grey gas pressure regulator cut in half showing a steel coil spring, a black rubber diaphragm and a small valve inside, with a small screened vent pointing down, then a grey gas meter box cut open showing two internal chambers, glowing warm orange gas flowing up from a yellow plastic pipe buried in the cut-away soil below and glowing cyan gas leaving toward the house"
PA="Photoreal premium CGI of $B, soft late-afternoon sunlight on painted wood siding, green lawn, the soil cut away like a cross-section under the lawn. Vertical 9:16 composition, the regulator and meter big in the middle. $N"
PB="Photoreal premium CGI exploded view of $B, the regulator parts floating slightly apart, dark studio background with warm and cool rim lights and glowing edges. Vertical 9:16 composition, the regulator big in the middle. $N"
PC="Photoreal premium CGI of $B, a snowy winter evening, warm window light, light snow on the ground and on the meter. Vertical 9:16 composition, the meter set big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
