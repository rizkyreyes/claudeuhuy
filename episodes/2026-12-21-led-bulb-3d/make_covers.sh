#!/usr/bin/env bash
# Cover heroes for led-bulb-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (LED BULB) must read at a glance: the whole household bulb, dome + finned body + screw base, cut open.
# Usage: bash episodes/2026-12-21-led-bulb-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no wattage markings, no people, no hands, no faces, no flames, no smoke clouds. Keep the top third of the image dark, calm and empty."
S="a standard household LED light bulb (A19 shape: frosted white glass dome, flared aluminium body with metal cooling fins, white plastic neck, threaded metal screw base)"
PA="Photoreal premium CGI cutaway of $S standing upright on a dark reflective table against a dark near-black background, the front half cut away in a clean cross-section: the dome glowing soft warm white, a round aluminium board with small yellow LED squares under it, and inside the base a green circuit board with a small blue cylindrical capacitor glowing red-orange hot with a faint heat shimmer, crisp highlights on the metal fins, the whole bulb large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI exploded view of $S floating in the dark on one vertical axis: the frosted dome lifted on top, the round aluminium LED board with glowing yellow squares, the finned aluminium body, the green driver circuit board with a small blue capacitor glowing red-orange hot, and the threaded screw base at the bottom, warm rim light, all parts large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of a closed frosted-glass dome ceiling light seen from below in a dim hallway, the glass bowl cut away in a clean cross-section to reveal $S inside pointing down, its base glowing orange hot and a red heat haze trapped under the glass, warm light on the ceiling, the fixture and the whole bulb large and clearly visible, dark ceiling at the top. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
