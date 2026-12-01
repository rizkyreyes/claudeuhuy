# Beat plan: bottle-cap-teeth-3d (cues = words of take 2, 73.60 s VO -> 74.98 s video, 2249 frames)
| Beat | Words (s, video time) | Hero (Blender) | Type | SFX |
|---|---|---|---|---|
| B1 hook | "Those twenty-one teeth on a bottle cap" 0.3 | Set A: crimped gold cap on an amber bottle, slow push; 21 gold dots light up tooth by tooth from the front | counter 0 -> 21 TEETH (frame 0), HOLD THE FIZZ IN, OR YOUR DRINK GOES FLAT | tooth ticks, pop, deny |
| B2 stake | "The gas inside is pushing up" 5.6 | through the glass: white gas arrows pulse up under the cap | GAS PUSHES UP | whoosh |
| B3 weak spot | "and one weak spot" 9.7 | one tooth bends open (shape key), red glow, cyan fizz particles hiss out | ONE WEAK SPOT, WEAK SPOT label, FIZZ HISSES OUT | deny, fizz-hiss |
| B4 anatomy | "It's a thin disc of steel" 12.1 | Set B: loose cap (flared teeth) floating, cyan plating shell on "plated", turns to show the teeth | THIN STEEL DISC, TIN OR CHROME PLATED, PLEATED INTO TEETH, TEETH label | impact, pop |
| B5 liner | "and inside sits a soft plastic liner" 18.5 | cap flips, the liner lifts out of it and glows | SOFT PLASTIC LINER, LINER label | pop |
| B6 factory | "At the factory, a filled bottle slides" 21.3 | Set C: bottling line, bottle slides under the crowning head, hopper of loose caps (GN scatter) | AT THE FACTORY, CROWNING HEAD | line hum, glass clinks, whoosh |
| B7 crimp | "A plunger holds the cap flat" 25.1 | plunger presses the cap down; cyan throat descends; teeth morph flared -> crimped under the lip | PLUNGER label, HOLDS IT FLAT, EVERY TOOTH BENT INWARD, UNDER THE LIP | press click, crimp-press x2 |
| B8 cut | "Now cut it in half" 34.5 | Set D: neck + cap cut at y = 0 (amber glass cut faces flash, white steel profile) | CUT IN HALF | whoosh, impact |
| B9 claws | "The teeth hook under the glass" 36.1 | close-up: the steel profile hooks under the bead | TOOTH label, LIKE TINY CLAWS | pop |
| B10 squash | "That grip pulls the cap down" 39.1 | cap moves down 0.3 mm, liner squashes (scale) and glows | THE GRIP PULLS IT DOWN, LINER label, SQUASHED ON THE RIM | whoosh, impact |
| B11 seal | "That squashed ring is the real seal" 44.6 | gold ring glows at the rim | THE REAL SEAL | ping |
| B12 gas/air | "It keeps gas in and air out" 47.1 | cyan arrows push up in the headspace; red oxygen dots fly in and bounce off the seal | GAS IN, AIR OUT, OXYGEN label, small "OXYGEN CAN MAKE BEER TASTE STALE" | pop, deny |
| B13 history | "The first crown cap was patented" 52.2 | Set E: aged 24-tooth cap drops in, 24 dots light up; today's 21-tooth cap joins, 21 dots | THE FIRST CROWN CAP, 1892, 24 TEETH, TODAY: 21, labels 1892 / TODAY | whoosh, impact, ticks, ping |
| B14 why | "Why twenty-one?" 60.2 | both caps, slow push | WHY 21?, NO SOLID ANSWER | whoosh, deny |
| B15 opener | "Two years later, Painter patented an opener" 63.3 | Set F: steel opener slides in, hooks under the teeth (OPENER label) | TWO YEARS LATER, THE OPENER, HOOKS UNDER THE TEETH | whoosh, scrape |
| B16 pop | "levers them up, and the cap pops off" 67.5 | opener rotates, teeth bend up (shape key), cap flies (kinematic) and falls on the table (rigid body), fizz + droplets, foam head (Mantaflow if baked) | LEVERS THEM UP, POP! | riser, cap-pop, fizz, clatter |
| B17 CTA | "Do you open yours with an opener, or something weirder?" 69.9 | wide: open bottle, cap + opener on the table, slow pull-out, cap rim glows gold, fade over the last 0.8 s | OPENER, OR SOMETHING WEIRDER? + TELL ME IN THE COMMENTS, NEXT: YOUR GAS METER (last 2 s) | impact, ping |

Gates: hook moves at frame 0 (camera push, counter slam), longest pause between words 0.28 s (no dead air > 1.2 s), counter 0 -> 21 is spoken
("twenty-one"); 24 / 21 / 1892 are spoken numbers shown as titles. Every C.<cue>, EV.<event> and label anchor in timeline.js exists in timeline.json
(node check 29 Nov). 50 duplicate captions dropped, 0 text layers outside the safe box.
fx power-ups: hdri (bundled "studio", background off), glare, particles x4 (hiss at the weak tooth, bubbles in the beer, fizz mist at the pop,
droplets at the pop), rigid body (the popped cap falls and bounces on the table; kinematic lift, then dynamic, scene gravity -9810 mm/s^2 because
1 unit = 1 mm), Mantaflow (foam gush out of the neck, res 48, ~2.5 s, laptop `--bake-fluid`, hidden without the cache; the fizz particles + foam
head tell it anyway), Geometry Nodes scatter (loose caps in the hopper on the bottling line), engine Cycles.
