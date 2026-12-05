#!/usr/bin/env bash
# Cover heroes for squeaky-floor-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# falsync.mjs falls back to Nano Banana by itself if the fal.ai balance is out (Rizky 30 Nov 2026).
# Usage: bash episodes/2026-12-24-squeaky-floor-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no feet, no shoes, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a technical cutaway of a home's wooden floor: honey-oak hardwood boards on top, a plywood subfloor sheet under them, a thick wooden floor joist below, a steel nail going down through the subfloor into the joist with a thin dark gap between the subfloor and the joist, the nail glowing red-hot where it rubs, soft cyan sound rings rising from the spot"
PA="Photoreal premium CGI of $B, the cut section in the foreground of a cozy hallway at winter dusk, a window with falling snow behind, warm lamp light. Vertical 9:16 composition, the floor section big in the middle. $N"
PB="Photoreal premium CGI dramatic macro close-up of $B, dark studio background with warm rim light and fine sawdust in the air. Vertical 9:16 composition, the nail and the gap big in the middle. $N"
PC="Photoreal premium CGI view from below in a clean basement crawlspace looking up at the underside of a wooden floor: plywood subfloor, wooden joists, one joist with a thin gap under the subfloor and a steel nail point glowing red in it, cyan sound rings, a warm work light and cool daylight from a small basement window. Vertical 9:16 composition, the joist and gap big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
