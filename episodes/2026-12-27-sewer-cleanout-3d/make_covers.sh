#!/usr/bin/env bash
# Cover heroes for sewer-cleanout-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm amber glow inside the cutaway, subject whole in the lower two thirds, top third dark and empty.
# The named object (the SEWER CLEANOUT) must read at a glance: the cap at the lawn, the whole riser and the Y on the sewer pipe, all visible.
# Usage: bash episodes/2026-12-27-sewer-cleanout-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Keep the top third of the image dark, calm and empty."
B="a residential sewer cleanout in a front lawn shown in a clean cross-section of the ground: a round white PVC threaded cap sits just above the grass, under it a straight white PVC riser pipe drops about a metre down through brown soil to a Y fitting on the buried 4-inch sewer pipe, the Y's curved branch sweeping toward the street, the sewer pipe sloping gently away from the concrete foundation wall of a house at one side"
PA="Photoreal premium CGI cutaway of $B, dark near-black night background, a warm amber glow lighting the inside of the riser and the Y fitting, crisp highlights on the white PVC, the whole cap, riser and Y visible, subject in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI cutaway of $B, dusk with a deep blue sky over a suburban street, the riser and the sewer pipe glowing warm amber from inside, a little dark water standing inside the riser, everything visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI cutaway of $B, dark studio background with a soft cool rim light, the ground section like a museum model block, the cap lifted slightly above the riser in an exploded view, warm amber light inside the pipes, cap, riser and Y visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
