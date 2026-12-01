# Beat plan: furnace-heat-exchanger-3d (cues = words of take 1, 74.48 s VO -> 75.86 s video, 2276 frames)
| Beat | Words (s, video time) | Hero (Blender) | Type | SFX |
|---|---|---|---|---|
| B1 hook | "The fire in your furnace never touches the air you breathe." 0.3 | Set A basement: furnace running, front panel lifts off and slides away (frame 0 motion), 4 cut-open cells with flames, cyan air beads around them, gold warm air up the plenum | THE FIRE NEVER TOUCHES YOUR AIR, FIRE label | panel clank, hum |
| B2 the wall | "A thin metal wall keeps them apart," 3.9 | Set D macro: one steel wall, flames + orange beads left, cyan beads right | ONE THIN METAL WALL, FIRE SIDE / AIR SIDE labels | impact, pop |
| B3 stake | "and if it cracks, carbon monoxide can ride your ducts into every room." 6.0 | jagged crack grows (glow + red particles cross); cut to Set H house section: red ghost beads ride the trunk + risers, every room turns red | IF IT CRACKS... (red), CARBON MONOXIDE, INTO EVERY ROOM, DUCTS label | crack snap, gas hiss, deny, wind |
| B4 thermostat | "When the thermostat calls for heat," 10.7 | Set T: wall thermostat, ring lights orange, signal dots run down the wall | THERMOSTAT: HEAT, PLEASE | click, pop |
| B5 inducer | "a small fan called the inducer starts first and clears out old exhaust." 12.5 | Set A close: inducer wheel spins up, grey "old exhaust" beads pulled out of the cells and up the flue | 1. INDUCER FAN, INDUCER label, CLEARS OLD EXHAUST | whir, whoosh |
| B6 burners | "Then the burners light, and the flames fire into a sealed metal chamber, the heat exchanger." 17.3 | igniter glows + sparks, flames pop on cell by cell, cells glow, orange hot-gas beads rise inside them | 2. BURNERS LIGHT, BURNERS label, SEALED METAL CHAMBER, THE HEAT EXCHANGER + label | ignite, ticks, impact, ping |
| B7 blower waits | "Outside the chamber, a bigger fan, the blower, waits a moment so it doesn't blow cold air." 22.9 | close on the still blower wheel under the deck | 3. THE BLOWER + label, WAITS..., NO COLD AIR | whoosh, tick |
| B8 airflow | "Then it pulls house air through the filter and pushes it across the hot metal." 28.4 | wide: blower spins up, cyan beads come down the return, through the filter, round the wheel and up between the cells | THROUGH THE FILTER, ACROSS THE HOT METAL | blower spin-up |
| B9 heat not exhaust | "The air picks up the heat, never the exhaust, and flows out your vents." 32.9 | camera rises to the plenum: beads turn gold above the cells; cut to Set H: gold beads to every room, rooms glow warm | HEAT: YES, EXHAUST: NEVER (red), WARM AIR label, OUT YOUR VENTS | ping, deny, pop |
| B10 flue | "The exhaust goes the other way, up a flue pipe to the outdoors." 37.3 | Set H: grey beads up the flue through the attic, wisps out of the cap into the snow | EXHAUST GOES THE OTHER WAY, FLUE PIPE label, TO THE OUTDOORS | whoosh, wind |
| B11 condensing | "Many newer furnaces add a second heat exchanger ... the exhaust can leave through a plastic pipe." 41.3 | Set A: stainless tube bank drops in on top of the cells; the metal flue becomes white PVC; condensate drips into a floor drain (Mantaflow) | A SECOND HEAT EXCHANGER + label, EVEN MORE HEAT, COOL ENOUGH FOR PLASTIC, PLASTIC PIPE label | impact, drips |
| B12 cycles | "But that metal heats up and cools down every time the furnace runs. After years of that, it can crack." 48.2 | Set D: the wall glows orange and fades blue 3x while it grows/shrinks; crack snaps open on "crack" | HEAT UP. COOL DOWN., EVERY TIME IT RUNS, YEARS LATER: A CRACK + CRACK label | metal ticks, crack snap, deny |
| B13 clogged filter | "A clogged filter makes it worse, because the metal runs too hot." 54.9 | Set A: filter turns grey with dust (GN scatter), air beads slow down, cells go red-hot | CLOGGED FILTER, METAL RUNS TOO HOT (red) | dust, deny |
| B14 leak | "Through a crack, exhaust can slip into the air stream." 58.5 | Set D: red-grey particles + red beads pass through the crack into the cyan air | EXHAUST SLIPS INTO YOUR AIR (red) | gas hiss bed |
| B15 invisible | "Carbon monoxide has no color and no smell." 62.0 | Set H: red rooms fade to clear | NO COLOR. NO SMELL. | impact, wind |
| B16 check | "That's why safety agencies say get your furnace checked every year," 65.3 | Set A wide, green outline frame lights around the furnace | CHECK IT EVERY YEAR (green) | ping |
| B17 alarm | "and put a carbon monoxide alarm in your home." 69.1 | Set E: CO alarm on the wall, green LED blinks, gold ring | + A CO ALARM, CO ALARM label | chirp, pop |
| B18 CTA | "When did you last change your furnace filter? Tell me in the comments." 71.7 | Set A: the dirty filter slides out of its slot, dust clumps drop to the floor (rigid body), slow pull-out, fade | WHEN DID YOU LAST CHANGE THE FILTER? + TELL ME IN THE COMMENTS, NEXT: WHY FROZEN PIPES BURST (last 2 s) | whoosh, dust thud, ping |

Gates: hook moves at frame 0 (panel lift + push-in, title from frame 0), longest pause between words 0.40 s (no dead air > 1.2 s), no counters
(no numbers spoken). Every C.<cue>, EV.<event> and label anchor in timeline.js exists in timeline.json (node check 1 Dec). 57 duplicate captions
dropped, 0 text layers outside the safe box, 0 labels skipped.
fx power-ups: hdri (bundled "night", background off, 0.5), glare (flames, glowing cells, crack, rings), particles x6 (igniter sparks, flue cap
wisps, snow over the house, 2 crack leaks, dust puff), rigid body (7 dust clumps dropping off the filter onto the basement floor), Mantaflow
(condensate trickle into the floor drain, res 48, ~3.5 s, laptop `--bake-fluid`, hidden without the cache), Geometry Nodes scatter (dust specks
on the filter, snow lumps on the yard), engine Cycles.
