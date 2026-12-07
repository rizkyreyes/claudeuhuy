# PLAN: gas-stove-igniter-3d (3d-110), "Every click on your gas stove is a spark of thousands of volts."
VO take 1 75.20 s (235 words, one take, no pauses capped), offset 0.30 s, video ~76.6 s, 30 fps, 1080x1920. Cues = words of the take (timeline.json `cues`; auto names = word, word2, word3 for repeats).
Sets (1 unit = 1 cm; generic range, no brand, no numerals in 3D, no people):
- R (x = 0): a freestanding gas range at real size in a kitchen (granite counters, tile backsplash, wood cabinets, worn wood floor). Cutaway: the cooktop plate lifts off and the grates fall aside (rigid) to show the wiring under it: 4 knob valves on a brass manifold, an ignition switch on every valve stem, white wires to one spark module at the back, white high-voltage leads to the 4 electrodes. Oven: the door hides for the oven beats; the oven floor is cut so the bake burner + glow bar under it show.
- S (x = 1000): macro of the knob stem with a cam that closes the switch contacts; the spark module cut open (capacitor that charges gold, ferrite transformer with copper coils, 4 output leads).
- M (x = 2000): one burner at ~6x scale cut in half: orifice, mixing throat, base with ports, cap; ceramic electrode + metal tip a short gap from the cap; spark bolts, gas (cyan) + air (white) beads, blue flame ring; water drops for the wet beat.
- O (x = 3000): oven bake burner tube + glow bar in its bracket + the safety valve cut open (bimetal strip over a poppet), wired in one loop (gold current beads); flames along the tube.
Colours: cyan = gas, white = air, gold = current / labels, blue-white = spark, orange = heat glow, red = danger.

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-4.4 | every / volts | HOOK: claim, moves in frame 1 | R: handheld walk-in to the range (0-1.8 s), push to the front-left burner; spark at "click", flame lights at "spark" | "THOUSANDS OF VOLTS" at "thousands" | click, spark zap, whoosh of flame |
| 2 | 4.4-8.9 | and / hot | the oven rule | R: door gone, look under the oven floor: glow bar heats orange at "glowing", flame runs along the bake burner at "hot" | "NO GAS UNTIL IT GLOWS" | hum, whoosh |
| 3 | 8.9-13.3 | without / it2 | STAKE | R: front-right burner, no spark: gas (red-cyan haze beads) pours out and spreads into the kitchen | red "NOTHING TO LIGHT IT" | hiss, deny thud |
| 4 | 13.3-17.0 | turn / closes | the switch | S: knob turns at "turn", the cam on the stem pushes the contact leaf shut at "closes", gold beads run down the wire | label IGNITION SWITCH; "LITE" knob tick | knob click, contact tick |
| 5 | 17.0-19.7 | that / cooktop | the module | R: cooktop plate lifts off, grates slide + fall onto the counter (rigid), module + wires revealed, module glows gold at "module" | label SPARK MODULE | lift whoosh, metal clatter |
| 6 | 19.7-24.4 | it4 / second | step-up | S: module cut open; capacitor charges (gold) and dumps into the transformer at a few pulses per second (cyan flash, beads out the leads) | label TRANSFORMER; "A FEW TIMES A SECOND" | charge whine, ticks |
| 7 | 24.4-31.0 | each / click4 | the spark | M: HV beads run up the lead, bolts jump tip -> cap on every click (sparks particles) | label ELECTRODE; "A FEW MILLIMETERS"; CLICK x3 pops | zap + click x3 |
| 8 | 31.0-35.6 | meanwhile / it5 | gas + air | M: cyan gas from the orifice + white air into the throat, out the ports; flame ring blooms at "lights" | "GAS + AIR"; label BURNER PORTS | hiss, whoosh |
| 9 | 35.6-43.6 | heres / one2 | the weird part | R top-down: wires from one module to all 4; all 4 electrodes spark together at "spark5"; gas only to one burner, it lights at "one2" | "ONE MODULE"; "ALL FOUR SPARK" | clicks x4 together |
| 10 | 43.6-47.9 | and5 / off | wet burner | M: water drops on the electrode, the spark stutters on/off | red "KEEPS CLICKING" | stuttering clicks, drip |
| 11 | 47.9-53.0 | the6 / valve | oven = no spark | R: door gone, look under the floor: glow bar + valve, gold loop line traces the wiring at "loop" | "NO SPARK"; labels GLOW BAR, GAS VALVE | deny tick, ping |
| 12 | 53.0-61.0 | cold / valve2 | resistance + bimetal | O: few slow current beads (cold, grey bar); "heats": bar glows dark red -> orange, beads speed up; strip inside the valve warms orange | "COLD = LITTLE CURRENT"; "CURRENT CLIMBS"; label METAL STRIP | low hum rising |
| 13 | 61.0-67.0 | only2 / in3 | the threshold | O: counter to 1,800°F; strip bends at "bend", poppet opens at "open", gas beads to the tube, flames run along it at "in3" | counter "1,800°F" | riser, clunk, whoosh |
| 14 | 67.0-71.7 | thats / lights2 | failure | O replay: weak bar glows dull, beads slow, strip bends only halfway; valve stays shut; red ring at "never" | red "WEAK IGNITER"; red "NEVER LIGHTS" | deny thud + clunk |
| 15 | 71.7-76.6 | did / comments | CTA | R: plate + grates back, front-left burner lit, slow pull-out of the kitchen | question "DID YOURS CLICK TODAY?" + "TELL ME IN THE COMMENTS"; "NEXT: THE NO-SCALD SHOWER" last 2 s (next row 3d-88 shower-scald-valve-3d) | pop + ping, pad out |

Gates: hook moves in frame 1 (handheld push-in, spark at 0.6 s); stake in sentence 3 ("gas would pour into your kitchen with nothing to light it"); spoken numbers on screen: 1,800°F (counter); "thousands" and "few" stay words; no dead air > 1.2 s (longest VO gap 0.48 s after "Click."); camera cuts every 2-6 s.
fx: hdri (interior, light only), glare (sparks, flames, glow bar), particles (sparks at the electrode), rigid (grates fall), scatter (crumbs on the counter), Cycles. Mantaflow not used (gas reads better as beads). Shake: opener 0-1.8 s only (upgrade.json).
