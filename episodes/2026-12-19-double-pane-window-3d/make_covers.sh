#!/usr/bin/env bash
# Cover heroes for double-pane-window-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-19-double-pane-window-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a double-pane window glass unit cut open like a technical cross-section: two thick sheets of glass with a gap between them, thick white fog and water droplets trapped inside the gap, the hollow aluminium spacer bar along the bottom edge cut open showing small white desiccant beads inside, a black rubber seal and grey sealant under it with a thin glowing red crack"
PA="Photoreal premium CGI of $B, set in a white window frame in a cosy living room wall, a snowy winter forest blurred outside, soft daylight. Vertical 9:16 composition, the window big in the middle. $N"
PB="Photoreal premium CGI extreme close-up of $B, dramatic dark studio background with a warm orange rim light, glowing cyan specks of gas in the gap. Vertical 9:16 composition, the cut edge big in the middle. $N"
PC="Photoreal premium CGI of a house window seen from inside at golden-hour sunset, the glass foggy and beaded with droplets only between the two panes, one corner of the window cut away to show the two panes, the gap and the aluminium spacer bar with desiccant beads. Vertical 9:16 composition, the window big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
