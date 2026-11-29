#!/usr/bin/env bash
# Cover heroes for gas-meter-regulator-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-07-gas-meter-regulator-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a generic residential natural gas meter set on the outside wall of a house: a yellow-painted steel riser pipe coming up out of the ground, a small shutoff valve, a grey bell-shaped gas pressure regulator with a small down-turned vent, and a grey box-shaped gas meter with four small round dials"
PA="Photoreal premium CGI cutaway of $B, the regulator cut cleanly in half to reveal a black rubber diaphragm under a silver coil spring and a small valve disc, glowing cyan gas flowing through the pipes, the ground in front cut away in cross-section showing brown soil and a yellow plastic gas line running to the street. Blue-hour winter dusk, warm window light, light snow on the lawn. Vertical 9:16 composition, the meter set big in the middle. $N"
PB="Photoreal premium CGI product shot of a generic gas pressure regulator cut in half, shown big on a dark glossy studio floor: black rubber diaphragm, silver coil spring, brass adjusting screw, valve disc and orifice, red glowing high-pressure gas entering on the left and cyan glowing low-pressure gas leaving on the right, dramatic rim light. Vertical 9:16 composition, the regulator filling the frame. $N"
PC="Photoreal premium CGI view of $B covered in fresh snow during a snowfall at night, the regulator vent crusted with ice and glowing red as a warning, a soft broom leaning nearby, the meter partly cut open to show glowing bellows inside, cold blue moonlight and a warm porch light. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
