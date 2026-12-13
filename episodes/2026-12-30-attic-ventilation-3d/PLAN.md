# PLAN: attic-ventilation-3d (3d-107), "Your attic is supposed to be ice cold in winter."
VO take 1 75.84 s (234 words), offset 0.30 s, video ~77.1 s, 30 fps, 1080x1920. Cues = words of the take (timeline.json `cues`, n-th occurrence = word+n).
One model, real metres: a one-storey gable house (8 x 10 m, 6/12 roof, 0.6 m overhangs) on a snowy lawn at dusk, cut in half at y = 0 (front shell only for the opener and the CTA). Section: bathroom (shower) | kitchen (stove + pot) | living corner (sofa); recessed ceiling light, plumbing vent pipe, attic hatch; ceiling joists + loose-fill insulation; rafters every 0.4 m, plywood sheathing, shingles, snow; soffit vents both sides, ridge slot under a ridge cap, baffles at the eaves, back gable wall (gable vent appears only for rule 2).
Colours: cyan = cold outside air / cold surfaces, gold = warm air leaving / the fix, white = vapour + frost, red = damage (rot, leaks, short circuit), orange = heat glow on a warm roof.

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-3.3 | your | HOOK: claim, moves in frame 1 | exterior: snowy house at dusk, snow falling, handheld push-in toward the roof; at "winter" the front half slides away (section), attic glows cyan, rooms warm gold | "ICE COLD ON PURPOSE" slam | wind bed, whoosh, ice crackle |
| 2 | 3.3-5.5 | holes | the holes | one frame of the left half section: soffit vent strip lights cyan, the ridge slot lights gold, first air beads | labels SOFFIT VENT, RIDGE VENT (tracked) | ping x2 |
| 3 | 5.5-8.9 | get | stake | inside the attic: plywood above goes dark, mold spreads, red pulse | "ROTS FROM THE INSIDE" red | creak, deny thud |
| 4 | 8.9-11.1 | under | intake | section at the eave: perforated soffit glows, first cyan beads enter | label SOFFIT VENTS | whoosh, air hiss |
| 5 | 11.1-14.7 | up | exhaust | ridge close-up: slot between the sheathing glows gold, ridge cap drops on ("cap") | label RIDGE VENT | saw buzz (short), cap thunk |
| 6 | 14.7-20.0 | warm | how it moves | wide section: cyan beads in at both soffits, sweep up under the roof, turn gold, out the ridge | "HOT AIR OUT" (gold, at "out") / "COLD AIR IN" (cyan, at "pulls") | airflow whoosh loop |
| 7 | 20.0-25.9 | why | house makes water | rooms: shower steam ("showers"), pot steam ("cooking"), soft puffs over the sofa ("breathing", no people) | "YOUR HOUSE MAKES WATER" | shower hiss, pot bubble, soft breath-like puff (no voice) |
| 8 | 25.9-30.5 | warm2 | leak paths | vapour climbs through the ceiling light, around the vent pipe, past the hatch; each gap flashes red on its word | labels LIGHT FIXTURE, PIPE, ATTIC HATCH | 3 ticks, steam hiss |
| 9 | 30.5-33.6 | it | condensation | vapour hits the cold plywood and freezes: white frost spreads under the roof | "FROST" (white, at "frost") | ice crackle |
| 10 | 33.6-38.8 | when | damage | frost melts, drips fall, insulation darkens (wet), mold patches grow on the wood | labels WET INSULATION, MOLD (red) | drips, squelch, deny thud |
| 11 | 38.8-40.9 | sealing | step one | gold seals snap round the light, pipe and hatch; vapour stops | "SEAL THE GAPS FIRST" gold | 3 seal pops, ping |
| 12 | 40.9-43.1 | moving | ventilation clears the rest | airflow beads sweep the attic, last vapour carried out the ridge, frost fades | "MOVING AIR CARRIES IT OUT" | airflow whoosh |
| 13 | 43.1-44.7 | now | snow | cut: eave + lower roof section, snow lands and builds on the roof | (caption only) | soft snow thump |
| 14 | 44.7-51.2 | a | warm roof melts | heat rises, plywood above the rooms glows orange; meltwater beads run under the snow to the cold overhang (cyan), freeze: ice ridge + icicles grow | "WARM ROOF" orange / label COLD OVERHANG cyan | heat hum, drips, ice crackle |
| 15 | 51.2-52.8 | thats | name it | ice ridge glows, camera kick | "ICE DAM" slam | impact, ice crack |
| 16 | 52.8-57.7 | water | the leak | pond grows behind the dam, beads slip under the shingles, drip down the wall, brown stain spreads on the ceiling; a chunk of ice breaks off the edge and falls (rigid, snow puff); short handheld shake | labels UNDER THE SHINGLES, CEILING LEAK (red) | trickle, drip, ice crack + thud |
| 17 | 57.7-60.1 | a2 | the fix | SPLIT (format-scan REF): wide section, left half blocked (insulation in the soffit, red; warm orange roof, dam stays), right half vented (cyan beads in, gold out, even snow) | "COLD ROOF = NO ICE DAM" + tracked BLOCKED (red) / VENTED (green) | airflow whoosh, ping |
| 18 | 60.1-61.7 | two | rules | wide attic | "2 RULES" pop | pop |
| 19 | 61.7-67.1 | keep | rule 1 baffle | eave: insulation heaped into the soffit (red), beads stop; baffle slides in (gold), insulation falls back, beads stream through the channel; dimension bar at "inch" | "KEEP THE SOFFITS CLEAR" / counter "1 INCH" (spoken) | squish, plastic slide, whoosh |
| 20 | 67.1-73.4 | and | rule 2 don't mix | wide attic: gable vent opens on the back wall; beads go gable -> ridge, soffit beads stop, soffits flash red | "DON'T MIX EXHAUST VENTS" / label GABLE VENT | louvre clack, deny thud |
| 21 | 73.4-77.1 | do | CTA | exterior dusk: icicles on the eave, slow pull-out, snow falling, fade | question title + "TELL ME IN THE COMMENTS"; "NEXT: HIDDEN EMERGENCY WATER" last 2 s (next row 3d-117 after the 7 Dec queue re-sort) | pop + ping, pad out |

Gates: hook moves in frame 1 (camera already pushing, snow falling); the only spoken number ("an inch") is on screen as a counter; no dead air > 1.2 s (longest VO gap 0.40 s); camera cuts every 2-5 s.
fx: hdri (winter dusk light), glare (glowing vents, heat, beads), particles (falling snow; ice-chunk snow puff), rigid (ice chunks off the dam), scatter (snow mounds + pine trees on the lawn), Cycles. Mantaflow not used (beads read better than a sim for air and thin meltwater). Shake: opener 0-2.7 s, ice-dam failure 52.8-54.3 s only (upgrade.json).

Build notes (cloud 6 Dec, resumed run): the section roof starts at the cut plane (y = 0); the front rake overhang only shows with the front gable shell (opener + CTA). Frost/mold shots look up at the deck underside from just in front of the cut. Extensions (blender.org) are blocked in the cloud: fx.extensions + shake only warn here; the laptop has them (upgrade.json shake windows 0-2.6 s and 52.8-54.3 s).


CTA (13 Dec 2026): "Follow for more hidden parts of your home." at 74.39 s, FOLLOW + MORE HIDDEN PARTS OF YOUR HOME; promise "Keep watching for this sneaky vent mistake.", closed by "That sneaky mistake? A gable vent next to a ridge vent can steal its air and skip the soffits.".