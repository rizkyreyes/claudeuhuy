#!/usr/bin/env bash
# Cover heroes for furnace-heat-exchanger-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-08-furnace-heat-exchanger-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a generic residential gas furnace (upright sheet-metal cabinet) with its front panel removed"
PA="Photoreal premium CGI cutaway of $B, standing in a dim concrete basement, cut open to reveal four tall clamshell heat exchanger cells glowing orange with blue-and-orange burner flames inside, bright cyan streams of house air flowing up around the outside of the hot cells, a metal flue pipe rising from the top, dramatic rim light. Vertical 9:16 composition, the furnace big in the middle. $N"
PB="Photoreal premium CGI cross-section of a two-storey suburban house at night in winter, snow on the ground and roof, the front wall cut away to show warm rooms, a gas furnace in the basement glowing orange inside, silver ducts carrying glowing air up to every room, a faint red haze drifting out of one floor vent as a warning. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI macro of the thin metal wall of a furnace heat exchanger, fire and orange glow on one side, cool cyan air flowing on the other side, a jagged glowing crack splitting the metal with faint red-grey wisps of gas leaking through into the cyan air, dark moody studio. Vertical 9:16 composition, the crack big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
