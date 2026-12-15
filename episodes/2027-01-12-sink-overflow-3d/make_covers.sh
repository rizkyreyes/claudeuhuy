#!/usr/bin/env bash
# Cover heroes for sink-overflow-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC; this script is only the fal.ai fallback.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (SINK OVERFLOW) must be whole and recognisable: a complete white bathroom sink with its little overflow hole, the hidden channel shown inside the porcelain.
# Usage: bash episodes/2027-01-12-sink-overflow-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no faces, no hands, no animals. Keep the top third of the image dark, calm and empty."
PA="Photoreal premium CGI cutaway of a white porcelain bathroom sink on a vanity, the whole basin cut in half front to back to show a hidden hollow channel inside the porcelain wall running from the small overflow hole near the rim down to the chrome drain below the stopper, water filling the basin and pouring into the overflow hole and glowing as it flows down the hidden channel, chrome faucet and P-trap visible, warm amber glow inside the channel, dark near-black background, the whole sink fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of a complete white porcelain bathroom sink floating against a dark studio background, semi-transparent x-ray porcelain revealing the overflow channel from the small hole near the rim down to the drain, the channel lined with dark green-black grime and soap scum, faint green odour wisps rising from the overflow hole, warm amber rim light, crisp porcelain highlights, whole sink and drain fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI cross-section of a bathroom: a white bathtub full of water with its round chrome overflow plate under the faucet, behind the tub wall the overflow pipe runs down to the tub drain and trap, a thin trickle leaking from behind the overflow plate into the wall and a brown water stain on the ceiling of the room below, warm amber light, dark near-black background, the whole tub and the pipes fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
