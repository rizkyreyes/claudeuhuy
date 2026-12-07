#!/usr/bin/env bash
# Cover heroes for persian-qanat-3d. From 5 Dec 2026 the heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16)
# from the PA/PB/PC prompts below (playbook Cover section); the cloud run does not call fal/Gemini.
# This script is only the fallback path (fal.ai gpt-image-2 via falsync.mjs) if Rizky asks for it.
# Look of 5 Dec 2026: dark background, warm glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (PERSIAN QANAT) must read at a glance: the whole system, mountain + mother well + sloping tunnel + shafts + fields.
# Usage: bash episodes/2026-12-22-persian-qanat-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no labels, no logos, no flags, no people, no animals, no faces, no modern pipes, no pumps, no concrete. Keep the top third of the image dark, calm and empty."
S="an ancient Persian qanat (a long, almost level underground water tunnel that slopes very gently from groundwater under a rocky mountain foot to green fields, a deep vertical mother well at the mountain end, and a row of vertical shafts up to the desert surface, each topped by a round ring of dug-out dirt like a small crater)"
PA="Photoreal premium CGI cross-section of $S in a sandy desert at dusk with a dark blue sky: the ground cut away in one long clean vertical slice so the tunnel shows as a glowing cyan line of flowing water under the sand, the mother well dropping deep under the mountain on the left, the water coming out on the right into green fields beside a small mud-brick village with palm trees, warm sunset light on the dunes, the whole system large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI aerial view from high above at golden hour of $S: a long straight line of crater rings crossing the sand toward a green oasis with mud-brick houses, the ground cut open along the line so the glowing cyan water tunnel and the shafts show underneath like an x-ray, long warm shadows, dark sky at the top. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI of a floating block of layered desert soil and rock against a dark near-black studio background, cut in half like a cake to show $S inside it: a vertical shaft from a crater ring on top down to a stone-lined tunnel carrying glowing cyan water with a warm amber glow, a small rocky mountain at one end and a strip of green fields at the other, crisp highlights, the whole block large in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
