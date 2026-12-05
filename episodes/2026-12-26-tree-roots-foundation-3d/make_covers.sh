#!/usr/bin/env bash
# Cover heroes for tree-roots-foundation-3d (playbook Cover section): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option
# (falsync.mjs falls back to Nano Banana when the fal balance is out; when both are out the laptop makes them in Google Flow from these prompts).
# Look of 5 Dec 2026: dark background, warm amber glow inside the cutaway, subject whole in the lower two thirds, top third dark and empty.
# The named object (the TREE ROOTS) must read at a glance: the whole tree + its root system + the house footing, all visible.
# Usage: bash episodes/2026-12-26-tree-roots-foundation-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Keep the top third of the image dark, calm and empty."
B="a big leafy tree standing in a yard a few metres from the corner of a red brick one-storey house, shown in a clean cross-section of the ground: the tree's whole root system spreads wide through pale dry cracked clay soil toward the house but stops short of the concrete foundation, the clay under the near corner of the house is dry and shrunken, that corner of the footing has sunk slightly and a diagonal stair-step crack runs up the brick wall from a window corner, wider at the top"
PA="Photoreal premium CGI cutaway of $B, dark near-black night background, a warm amber glow lighting the roots and the crack from inside, crisp highlights on the brick and the bark, the whole tree, the whole root system and the house corner visible, subject in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI cutaway of $B, hot late summer evening, dark orange-brown sky, warm amber glow along the roots drinking from the soil, the dry clay glowing faintly, everything visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI cutaway of $B, dark studio background with a soft cool rim light, the ground section like a museum model block, warm amber light inside the roots and the wall crack, tree, roots and footing visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
