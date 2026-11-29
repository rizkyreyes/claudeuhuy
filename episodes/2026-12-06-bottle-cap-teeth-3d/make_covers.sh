#!/usr/bin/env bash
# Cover heroes for bottle-cap-teeth-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-06-bottle-cap-teeth-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no printing on the cap, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a plain unbranded gold metal crown bottle cap with its pleated teeth crimped under the lip of a brown glass bottle neck"
PA="Photoreal premium CGI cross-section cutaway of $B: the bottle neck and the cap cut cleanly in half, showing the glass wall, the steel cap teeth hooking under the glass lip like claws, and a thin soft liner squashed on the rim glowing warm gold, glowing cyan arrows of gas pushing up from the fizzy amber drink inside. Dark studio with dramatic rim light and a glossy reflective floor. Vertical 9:16 composition, the neck and cap big in the middle. $N"
PB="Photoreal premium CGI shot of $B popping off: a steel bottle opener levering the cap up, the cap flying off with its teeth bent, a burst of fizz and droplets glowing in the light, on a dark wooden bar counter at night with warm bokeh lights. Cinematic, high-tech look. Vertical 9:16 composition, the bottle top big in the frame. $N"
PC="Photoreal premium CGI macro of $B seen from slightly above, the 21 pleated teeth catching golden sunset light, the cap partly cut away in cross-section to reveal the glowing liner and the glass lip, condensation droplets on the cold bottle, soft sky background at golden hour. Vertical 9:16 composition, the cap filling the frame. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
