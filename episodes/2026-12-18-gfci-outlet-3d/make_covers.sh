#!/usr/bin/env bash
# Cover heroes for gfci-outlet-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-18-gfci-outlet-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a generic white GFCI wall outlet with two push buttons between its two sockets, cut in half like a technical cutaway, showing its insides: a copper-wound ring sensor around two copper conductors, a small green circuit board, a copper solenoid coil with a steel plunger, and spring-loaded silver contacts, glowing cyan and gold internal light"
PA="Photoreal premium CGI of $B, floating in front of a modern bathroom vanity with a sink full of water and a black hair dryer lying in the water, soft morning daylight, wet reflections. Vertical 9:16 composition, the outlet big in the middle. $N"
PB="Photoreal premium CGI extreme close-up of $B, a bright red electric spark arcing between the opening contacts, deep blue-black studio background with bokeh. Vertical 9:16 composition, the cutaway big in the middle. $N"
PC="Photoreal premium CGI of $B, mounted on a cut-away tiled kitchen backsplash next to a sink with running water, warm sunset light through a window, the wall section showing the cable going in. Vertical 9:16 composition, the outlet big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
