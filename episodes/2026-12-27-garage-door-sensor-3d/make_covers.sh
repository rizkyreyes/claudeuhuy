#!/usr/bin/env bash
# Cover heroes for garage-door-sensor-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (GARAGE DOOR SENSORS) must read at a glance: the whole garage door opening with both small sensors low on each side and the beam between them.
# Usage: bash episodes/2026-12-27-garage-door-sensor-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Keep the top third of the image dark, calm and empty."
B="a white sectional garage door half closed in a one-car garage, two small black safety sensors mounted low on each side of the opening a few inches above the concrete floor, a thin glowing cyan infrared beam stretched straight across the floor between them, a red ball rolling into the beam and the beam turning red at that point"
PA="Photoreal premium CGI cutaway of $B, dark near-black night background, warm amber light spilling from inside the garage, crisp highlights on the door panels and the sensors, the whole door opening and both sensors visible, subject in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of $B, seen from the driveway at golden hour, low warm sun, long shadows, the glowing beam very visible, the whole garage door and both sensors in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI cutaway of $B, dark studio background, the garage shown as a sliced section model with the ceiling opener visible, cool rim light, warm amber glow from the opener light, door, sensors and beam in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
