#!/usr/bin/env bash
# Cover heroes for downspout-drain-3d (playbook Cover section): fal.ai openai/gpt-image-2, MEDIUM, 1088x1920, one image per option
# (falsync.mjs falls back to Nano Banana when the fal balance is out). Look of 5 Dec 2026: dark background, warm amber glow inside the cutaway,
# subject whole in the lower two thirds, top third dark and empty for the title. The named object (the buried downspout) must be complete.
# Usage: bash episodes/2026-12-25-downspout-drain-3d/make_covers.sh [A B C]
set -e
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then . ../../pipeline3d/bin/env.sh; else FFMPEG=ffmpeg; fi
export NODE_USE_ENV_PROXY=1
N="No text, no letters, no numbers, no digits, no labels, no logos, no brand names, no people, no hands, no faces, no animals. Keep the top third of the image dark, calm and empty."
B="a complete white rain downspout running down the corner of a house wall from the roof gutter, at the bottom it goes into the ground through a black adapter and continues as a solid white buried drain pipe, shown in a clean cross-section of the soil, sloping gently away from the house foundation to a round green pop-up emitter cap that sits flush with the lawn several feet away, the cap lifted open with water bubbling out onto the grass"
PA="Photoreal premium CGI cutaway of $B, dark near-black night background, a warm amber glow lighting the inside of the pipe and the soil section, crisp highlights on the white plastic, the whole downspout and the whole buried pipe visible, subject in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI cutaway of $B, heavy rain at dusk, dark stormy background, warm amber glow along the water inside the buried pipe, the basement wall of the house dry beside it, the whole downspout and buried line visible in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI cutaway of $B, dark studio background with a soft cool rim light, a cutaway soil block like a museum model, warm amber light inside the pipe, the whole line from gutter to emitter visible in the lower two thirds. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do
  eval P=\$P$X
  node ../../pipeline/falsync.mjs image cover/hero_$X.jpg 1088x1920 medium "$P"
  "$FFMPEG" -v error -y -i cover/hero_$X.jpg cover/hero_$X.png
done
