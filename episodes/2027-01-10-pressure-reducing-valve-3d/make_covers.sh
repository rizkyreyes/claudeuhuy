#!/usr/bin/env bash
# Cover heroes for pressure-reducing-valve-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC; this script is only the fal.ai fallback.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (PRESSURE VALVE) must be whole and recognisable: the bell-shaped regulator on a copper main, cut in half to show the spring.
# Usage: bash episodes/2027-01-10-pressure-reducing-valve-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no faces, no animals. Keep the top third of the image dark, calm and empty."
PA="Photoreal premium CGI of a bronze bell-shaped water pressure reducing valve on a copper water main against a dark basement wall, the valve cut in half to show a chrome coil spring, a black rubber diaphragm and glowing red water on one side turning glowing blue on the other, warm amber rim light, the whole valve fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI exploded view of a household water pressure reducing valve: bronze body, coil spring, rubber diaphragm, brass seat and adjusting screw floating apart in a line above the copper pipe, dark studio background with a warm amber glow, the whole valve fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of a bronze pressure reducing valve on a copper pipe in a dim basement, glowing red high-pressure water entering from the left and calm blue water leaving on the right, an analog pressure gauge with its needle in a red zone in the soft-focus background, dark near-black background, the whole valve fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
