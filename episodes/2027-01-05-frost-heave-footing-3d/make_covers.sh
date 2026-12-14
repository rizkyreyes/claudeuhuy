#!/usr/bin/env bash
# Cover heroes for frost-heave-footing-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC (playbook Cover section);
# this script is only the fal.ai fallback. Look of 5 Dec 2026: dark sky, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (FROST HEAVE) must read at a glance: a whole small house lifted on a cracked shallow footing by glowing ice layers in the soil.
# Usage: bash episodes/2027-01-05-frost-heave-footing-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no faces, no animals. Keep the top third of the image dark, calm and empty."
PA="Photoreal premium CGI cross-section of a whole small suburban house on a snowy winter night, the ground cut open in front like a diorama: brown soil with stacked glowing pale-blue ice layers under the concrete footing pushing the house and its footing visibly upward with a gap and a crack in the foundation, warm amber light glowing from the house windows, the whole house and the soil section large and fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI side-by-side cross-section in a dark studio: two identical small houses on snowy ground; the left one on a shallow footing lifted and tilted by glowing ice layers in the soil, the right one on a deep footing far below a glowing cyan horizontal frost line, standing level; warm amber rim light, both houses and the soil fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI cutaway of a snowy backyard at dusk: a wooden fence post pushed up out of the frozen ground with a clean unweathered band showing, below it the soil cut open with glowing blue ice lenses, a house corner with a cracked concrete foundation beside it, amber porch light, everything fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
