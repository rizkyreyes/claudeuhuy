#!/usr/bin/env bash
# Cover heroes for knob-and-tube-3d. Heroes are made on the laptop in Google Flow (Nano Banana 2.1, 9:16) from PA/PB/PC; this script is only the fal.ai fallback.
# Look of 5 Dec 2026: dark background, warm amber glow, subject whole in the lower two thirds, top third dark and empty.
# The named object (KNOB AND TUBE) must be whole and recognisable: white porcelain knobs on an old wooden joist holding two separate cloth-covered wires, plus a porcelain tube through a joist.
# Usage: bash episodes/2027-01-11-knob-and-tube-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no faces, no hands, no animals. Keep the top third of the image dark, calm and empty."
PA="Photoreal premium CGI cutaway of an old house attic at night: rough old wooden ceiling joists with glossy white porcelain knobs nailed to them, two separate dark cloth-covered electrical wires running in parallel along the knobs a hand-width apart, one wire passing through a white porcelain tube in a joist that is cut in half to show the tube inside, the wires glowing a soft warm amber, fluffy insulation starting to pile up next to them, dark near-black background, the whole run of knobs and the tube fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of a cross-section of an old attic floor: wooden joists, a lath-and-plaster ceiling below, a long run of white porcelain knobs holding two cloth-covered wires, half of the run buried under grey blown-in insulation where the wire glows hot orange-red and the wood next to it is scorched, the other half in open air glowing calm amber, dark studio background, the whole joist and wire run fully visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI exploded view on a dark studio background: one old wooden joist section with two glossy white porcelain knobs and a porcelain tube lifted slightly out of their spots, a dark cloth-covered copper wire running through them, small gaps showing how the knob holds the wire off the wood, warm amber rim light, crisp porcelain highlights, the whole joist, knobs, tube and wire fully visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
