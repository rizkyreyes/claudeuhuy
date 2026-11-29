# Beat plan: gas-meter-regulator-3d (cues = words of take 3, 74.24 s VO -> 75.54 s video, 2266 frames)
| Beat | Words (s, video time) | Hero (Blender) | Type | SFX |
|---|---|---|---|---|
| B1 hook | "The gas coming into your house has no smell at all" 0.3 | exterior meter set at dusk, riser in x-ray (front half off), cyan/red beads flowing, slow push-in | NO SMELL AT ALL (frame 0), GAS LINE label | impact, wind |
| B2 claim + stake | "That rotten egg smell is added on purpose" 3.9 | gold odorant dots join the beads, gold wisp from the shutoff (leak), red light pulse on "explode" | ROTTEN EGG SMELL, ADDED ON PURPOSE, CATCH A LEAK BEFORE IT EXPLODES | pop, hiss, deny |
| B3 1937 | "In 1937, a leak nobody could smell" 8.7 | generic 1930s brick school block, dim; windows + red under-glow + dark smoke on "blew" (no people, no blast detail) | 1937, A LEAK NOBODY COULD SMELL, NEW LONDON, TEXAS, ALMOST 300 PEOPLE DIED | impact, boom |
| B4 mercaptan | "Now, gas companies add a sulfur compound" 16.0 | odorant tank on a cut-open main, drop falls in (Mantaflow, laptop bake), gold dots mix into cyan gas | ODORANT label, A SULFUR COMPOUND, MERCAPTAN | drip, impact |
| B5 smell first | "so you smell a leak long before" 19.8 | glass gauge: gold fill rises to the gold ring (1/5), red ring far above | LONG BEFORE IT CAN BURN, YOU SMELL IT / IT CAN BURN labels | riser, ping, deny |
| B6 half the system | "The smell is only half the system" 22.5 | soil cutaway: riser dives into the ground, service line on the cut face to the street main; main glows red, dense beads | ONLY HALF THE SYSTEM, SERVICE LINE + GAS MAIN labels, UP TO 60 PSI counter | whoosh, ticks, ping |
| B7 stove | "Your stove wants about a quarter psi" 29.2 | studio stove, one small blue burner ring lights | YOUR STOVE, 1/4 PSI, "about 7 inches of water column" | burner, impact |
| B8 regulator | "That's this bell by your meter" 32.0 | exterior: regulator glows gold, meter beside it | THE REGULATOR, METER label | impact, pop |
| B9 inside | "Inside, a rubber diaphragm sits under a spring" 34.9 | regulator cut in half (3x): red high-pressure beads in, cyan out; diaphragm then spring glow; cyan haze under the diaphragm | FROM THE STREET / TO THE HOUSE / DIAPHRAGM / SPRING labels, GAS PUSHES UP (cyan arrow), SPRING PUSHES DOWN (gold arrow) | room, creak, impact |
| B10 furnace on | "Turn on the furnace, pressure dips" 41.6 | haze fades, diaphragm drops, valve disc opens wide, beads speed up | FURNACE ON, PRESSURE DIPS, VALVE OPENS, VALVE label | creak, clunk |
| B11 furnace off | "Turn it off, pressure climbs" 46.5 | haze brightens, diaphragm lifts, disc seats on the orifice, beads stop | FURNACE OFF, PRESSURE CLIMBS, VALVE SHUTS, NO POWER NEEDED | creak, clunk (shut), ping |
| B12 meter | "Then the meter counts" 51.9 | meter cut in half: two bellows fill/empty in turn, flag rods, crank, valve covers slide, 4 dials turn | THE METER COUNTS, BELLOWS + DIALS labels, CUBIC FEET | bellows ticks, meter ticks |
| B13 vent | "Above the spring is a tiny vent" 58.3 | regulator cutaway, vent ring glows cyan, air dots breathe in/out as the diaphragm moves | A TINY VENT | breaths |
| B14 winter | "In winter, snow or ice can block it" 60.7 | exterior: snowfall (particles), snow piles over the regulator, ice on the vent tip (glows red), pressure spike = fast beads, then nearly stopped | WINTER, SNOW + ICE BLOCK IT, VENT label, PRESSURE SPIKES, OR DROPS TO NOTHING | wind, deny, hiss |
| B15 clear it | "So clear it with your hands or a soft broom" 66.7 | soft broom sweeps, snow chunks fall (rigid body), shovel pops in glowing red | CLEAR IT BY HAND, OR A SOFT BROOM, NEVER A SHOVEL | sweeps, thuds, deny |
| B16 CTA | "Is your gas meter outside, or down in the basement?" 70.7 | pull-out to the house wall, meter glows gold, fade over the last 0.8 s | the question + TELL ME IN THE COMMENTS, NEXT: THE HOLE IN A POT LID (last 2 s) | impact, ping |

Gates: hook moves at frame 0 (push-in, beads, title slam); longest VO pause 0.48 s (no dead air > 1.2 s); counter 0 -> 60 only on the
spoken "sixty"; every C.<cue>, EV.<event> and label anchor in timeline.js exists in timeline.json (node check 29 Nov).
fx power-ups: hdri (bundled "sunset", background ON for the exterior; studio sets have backdrops), glare, particles x4 (gold leak wisp,
school smoke, snowfall, plus the vent "breathing" air beads as baked objects), rigid body (6 snow chunks fall when swept, kinematic until
"hands", baked), Mantaflow (odorant drop into the main, res 48, ~2.5 s, laptop `--bake-fluid`, hidden without the cache; the gold dots tell
it anyway), Geometry Nodes scatter x2 (pebbles in the snowy lawn, studio grit), engine Cycles.
