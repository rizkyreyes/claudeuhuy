#!/usr/bin/env bash
# Cover heroes for attic-ventilation-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (ATTIC VENTS) must read at a glance: a whole gable roof cut open with soffit vents and a ridge vent visible.
# Usage: bash episodes/2026-12-30-attic-ventilation-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Keep the top third of the image dark, calm and empty."
B="a small one-storey American house with a simple gable roof, perforated soffit vents under both roof overhangs and a continuous ridge vent along the peak under a ridge cap"
PA="Photoreal premium CGI cutaway of $B at night in winter, set against a dark near-black background: the front of the house cut away like an architectural section, warm amber light in the rooms below, the attic above with insulation on the floor, glowing cyan streams of cold air flowing in at both eaves and rising under the roof boards, a warm gold stream leaving through the ridge slot, a clean layer of snow on the roof, the whole house large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI cross-section of $B in a dark studio, the house split down the middle into two halves: the left half of the roof glowing warm orange from below with a thick ridge of blue ice and icicles at the eave, the right half cold and dark with an even snow layer and cyan air flowing under the roof boards from the soffit to the ridge, warm amber light in the rooms below, the whole house large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI cutaway of $B at dusk in deep snow among dark pine trees, seen from the front corner, the gable end wall cut away to reveal the attic: wooden rafters, pink insulation on the attic floor, white frost crystals on the underside of the roof boards on one side, warm amber glow from the rooms below, icicles on the eave, the whole house large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
