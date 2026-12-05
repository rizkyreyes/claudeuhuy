#!/usr/bin/env bash
# Cover heroes for faucet-cartridge-3d (playbook Cover section, 14 Nov 2026): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option.
# falsync.mjs falls back to Nano Banana by itself if the fal.ai balance is out (Rizky 30 Nov 2026).
# Usage: bash episodes/2026-12-25-faucet-cartridge-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no feet, no shoes, no hands, no faces, no animals. Leave the top fifth of the image calm and simple."
B="a chrome single-lever bathroom faucet shown as a technical cutaway: the faucet body cut open revealing a green plastic cartridge, and inside it two white polished ceramic discs stacked, the top disc with a slot channel, glowing red hot water and glowing blue cold water coming up through two holes and mixing purple in the channel, a clear stream of water falling from the spout"
PA="Photoreal premium CGI of $B, on a dark granite bathroom counter with a white sink and warm beige tiles, soft morning light. Vertical 9:16 composition, the faucet big in the middle. $N"
PB="Photoreal premium CGI dramatic macro close-up of the two white ceramic faucet discs exploded apart above the cartridge, red and blue glowing water jets through their holes mixing into purple, water droplets in the air, dark studio background with rim light. Vertical 9:16 composition, the discs big in the middle. $N"
PC="Photoreal premium CGI of $B, in a modern kitchen at golden hour by a window. Vertical 9:16 composition, the faucet big in the middle. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
