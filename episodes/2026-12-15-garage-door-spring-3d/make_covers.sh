#!/usr/bin/env bash
# Cover heroes for garage-door-spring-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-15-garage-door-spring-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals, no cars. Leave the top fifth of the image calm and simple."
B="the inside of a home garage looking at a closed white sectional garage door, and above the door a steel torsion shaft with a long black coiled torsion spring glowing hot orange with stored energy, grooved cable drums at both ends and thin steel cables running down the sides of the door, a ceiling-mounted garage door opener rail"
PA="Photoreal premium CGI of $B, clean modern garage with warm overhead light, the glowing spring the brightest thing in the image. Vertical 9:16 composition, the door and the glowing spring big in the middle. $N"
PB="Photoreal premium CGI close-up of $B, low dramatic camera looking up at the spring, the spring cracked in the middle with a bright red-orange flash and small metal sparks at the break, dark moody garage with a deep teal rim light. Vertical 9:16 composition, the spring big in the middle. $N"
PC="Photoreal premium CGI of $B, the door half open with rainy daylight outside and wet driveway reflections, the spring glowing orange above. Vertical 9:16 composition, the door and spring big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
