#!/usr/bin/env bash
# Cover heroes for toilet-wax-ring-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# Usage: bash episodes/2026-12-12-toilet-wax-ring-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no hands, no animals. The named object must be complete, uncropped and instantly recognisable at a glance. The top third of the image is very dark and empty (room for the title); the object sits in the lower two thirds."
B="a complete white porcelain toilet (tank, lid, bowl and base all fully visible, nothing cropped) shown as a technical cutaway: the floor under it is sliced open in cross-section (tile, plywood subfloor, wooden joists, a white drain pipe rising into a black closet flange with two brass bolts), and a thick golden-amber wax ring, clearly a fat donut-shaped ring, sits between the toilet outlet horn and the flange, lifted slightly in an exploded view so its round ring shape reads instantly, glowing warm amber from inside"
PA="Photoreal premium CGI of $B, straight front view, near-black studio background, warm amber glow from the wax ring lighting the cut floor, crisp highlights on the porcelain. Vertical 9:16. $N"
PB="Photoreal premium CGI of $B, three-quarter view, the toilet floating a little above the floor in an exploded vertical stack (toilet, glowing wax ring, flange, pipe) so every part is separate and obvious, dark bathroom background with a soft teal rim light. Vertical 9:16. $N"
PC="Photoreal premium CGI of $B, the toilet and floor cut in half lengthwise as a side cross-section showing the path from the bowl through the horn, the glowing wax ring, the flange and down the drain pipe, near-black background, warm amber key light. Vertical 9:16. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
