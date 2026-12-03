#!/usr/bin/env bash
# Cover heroes for toilet-wax-ring-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-12-toilet-wax-ring-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. Leave the top fifth of the image calm and simple."
B="a white porcelain toilet standing on a tiled bathroom floor, shown as a technical cutaway: the floor is sliced open in cross-section right under the toilet, revealing the layers of tile, a plywood subfloor and wooden floor joists, a white drain pipe rising up between the joists into a dark plastic closet flange on the floor, two brass closet bolts, and a thick squashed golden-amber wax ring sealing the toilet's outlet horn onto the flange; the wax ring glows warm gold as the hero of the image"
PA="Photoreal premium CGI of $B, clean bright modern bathroom with pale blue-green wall tiles behind, soft daylight from a window, crisp cut faces of the floor layers. Vertical 9:16 composition, the toilet and the glowing wax ring big in the middle. $N"
PB="Photoreal premium CGI close-up of $B, low camera at floor level, the cut floor section and the glowing golden wax ring filling the middle of the frame, a thin trickle of blue water escaping through a crack in the wax and a dark wet rot stain spreading into the plywood subfloor, dark studio background with a deep teal rim light. Vertical 9:16 composition, the wax ring big in the middle. $N"
PC="Photoreal premium CGI of $B, seen as a two-storey cutaway of a house at sunset: the bathroom floor above and below it the ceiling of the room underneath with a brown water stain, warm orange sunset light through a window, dramatic contrast. Vertical 9:16 composition, the toilet and the glowing wax ring big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
