#!/usr/bin/env bash
# Cover heroes for fire-sprinkler-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (FIRE SPRINKLER) must read at a glance: one whole pendent sprinkler head, brass, with its red glass bulb and toothed deflector.
# Usage: bash episodes/2026-12-28-fire-sprinkler-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Keep the top third of the image dark, calm and empty."
B="one pendent fire sprinkler head pointing down from a ceiling: a brass threaded body, two brass frame arms meeting below, a slim glass bulb filled with red liquid held between them, and a flat round toothed deflector plate at the bottom"
PA="Photoreal premium CGI cutaway of $B, the brass body cut in half like a museum cutaway so the water inside the pipe fitting and the small plug resting on the bulb are visible, dark near-black background, a warm amber-red glow from the bulb, crisp brass highlights, the whole head fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of $B, on a dark ceiling at the exact moment the red bulb bursts: tiny glass shards flying, a wide umbrella of water spray fanning out from the deflector, warm orange fire glow lighting it from below, the whole head fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of $B, exploded view: the plug, the red glass bulb and the toothed deflector lifted apart from the brass body in a neat vertical line, dark studio, cool rim light and a warm amber glow on the bulb, everything fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
