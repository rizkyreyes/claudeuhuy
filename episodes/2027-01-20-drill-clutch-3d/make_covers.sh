#!/usr/bin/env bash
# Cover prompts for drill-clutch-3d. Heroes are made in Google Flow (Nano Banana 3, 9:16) from PA/PB/PC. Prints the prompts: bash make_covers.sh [A B C]
N="No text, no letters, no numbers, no labels, no logos, no brand names, no people, no faces, no hands, no animals, no fire. Keep the top third of the image dark, calm and empty."
PA="Photoreal premium CGI of a whole yellow and black cordless drill, the ring behind the chuck cut open to show shiny steel balls pressed by a copper spring against a steel ring gear, warm glow at the balls, dark workshop, wood shavings, the whole drill large in the lower two thirds. Vertical 9:16 composition. $N"
PB="Photoreal premium CGI of a whole yellow and black cordless drill driving a brass screw into a wooden board, a bright orange glow around the ring behind the chuck, wood shavings flying, dark workshop with soft lamps, the whole drill large in the lower two thirds. Vertical 9:16 composition. $N"
PC="Photoreal premium CGI cutaway close view of a drill clutch, steel ring gear with wavy bumps, eight shiny steel balls, thick copper spring, brass gears, a whole yellow cordless drill small and clear behind it, dark workshop, the clutch large in the lower half. Vertical 9:16 composition. $N"
for X in ${@:-A B C}; do eval P=\$P$X; echo "== $X"; echo "$P"; done
