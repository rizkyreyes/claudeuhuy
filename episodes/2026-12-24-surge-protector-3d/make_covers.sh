#!/usr/bin/env bash
# Cover heroes for surge-protector-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# falsync.mjs falls back to Nano Banana by itself if the fal.ai balance is out (Rizky 30 Nov 2026).
# Usage: bash episodes/2026-12-24-surge-protector-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no feet, no shoes, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a white household surge protector power strip shown as a technical cutaway: the plastic housing cut open, brass, silver and copper bus bars inside, a small blue disc-shaped varistor wired between the hot bar and the ground bar, a glowing red electrical spike coming in through the cord and diving through the blue disc into the green ground wire, warm golden current flowing on to the plugs"
PA="Photoreal premium CGI of $B, on a wooden living-room floor at night behind a TV cabinet, a window with a lightning bolt outside. Vertical 9:16 composition, the power strip big in the middle. $N"
PB="Photoreal premium CGI dramatic macro close-up of $B, dark studio background with cyan and red rim light, tiny sparks in the air. Vertical 9:16 composition, the blue disc and the spike big in the middle. $N"
PC="Photoreal premium CGI of $B, floating above a stormy night sky with lightning over a suburban house roofline. Vertical 9:16 composition, the power strip big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
