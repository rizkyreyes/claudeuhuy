#!/usr/bin/env bash
# Cover heroes for washer-counterweight-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (WASHING MACHINE) must read at a glance: one whole front-load washer with the side cut away, the hanging tub and the concrete blocks visible.
# Usage: bash episodes/2026-12-29-washer-counterweight-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Keep the top third of the image dark, calm and empty."
B="one white front-load washing machine with a round chrome door, its side panel cut away to show the inside: a grey outer tub hanging on two coil springs from the top and two dampers underneath, the steel drum inside, and grey concrete counterweight blocks bolted onto the top and the front of the tub"
PA="Photoreal premium CGI cutaway of $B, the concrete blocks lit with a warm amber rim glow so they stand out, dark near-black studio background, crisp reflections on the chrome door, the whole washer fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of $B, in a dim laundry room at night, the drum spinning with motion blur and a wet towel lump inside, a soft cyan glow from inside the drum and warm amber light on the concrete blocks, the whole washer fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI exploded view of $B: the concrete blocks lifted up and forward from the tub in a neat line with their bolts floating beside them, the springs and dampers visible, dark studio, cool rim light and a warm amber glow on the concrete, everything fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
