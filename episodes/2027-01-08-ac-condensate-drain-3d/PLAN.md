# PLAN: ac-condensate-drain-3d (3d-128, Fri 8 Jan AM), "That white pipe dripping outside your house is pulling water out of the air you breathe."
VO take 1 76.80 s (245 words, 1,275 characters, eleven_v4_turbo / Liam) -> 16 pauses capped at 0.28 s -> 74.78 s; offset 0.30 s, video 76.08 s. Originals *.orig. Word times = ElevenLabs alignment.
Ending = open loop + spoken FOLLOW (Rizky 10 Dec format): promise "Keep watching for the one drip that means something is wrong." closed by "Here's that warning drip ... often right over a window. If water drips there, your main drain is clogged."
Sets: (E) house exterior x = 0 (siding wall, window, drain stub at the foundation, backup line over the window, condenser, lawn); (A) attic cutaway x = 3000 (x-ray air handler: blower, A-coil, coil pan, drain + U-trap through the gable, ceiling + room below; backup pan, secondary line, float switch pop in on "backup"); (T) big clear U-trap macro x = 6000; (S) studio x = 8000 (sweating soda can, gallon jugs).
Colours: blue = water, cyan = humid air / cold coil, green = algae, red = danger, gold = the backup / the fix, pale yellow = vinegar.

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-5.2 | that | HOOK: claim | push in on the white pipe at the foundation, drops falling, splash rings | "IT'S PULLING WATER OUT OF THE AIR" | yard bed, drips |
| 2 | 5.2-9.3 | your2 | answer | CUT attic x-ray: blower spins, cyan humid air through the coil | "YOUR AC WRINGS OUT THE AIR" | fan hum, whoosh |
| 3 | 9.3-12.8 | keep | open loop | CUT the pipe above the window, red warning rings | "ONE DRIP MEANS TROUBLE" | impact |
| 4 | 12.8-20.9 | inside | mechanism | CUT coil close: fins glow cold on "colder"; drops grow on the fins on "turns" | label COIL, "BELOW THE DEW POINT", label WATER | pop, ticks |
| 5 | 20.9-23.3 | like | analogy | CUT sweating soda can | "LIKE A COLD SODA CAN" | fizz/tick |
| 6 | 23.3-26.7 | on2 | stake/scale | CUT three gallon jugs fill | "GALLONS A DAY" | pour |
| 7 | 26.7-31.0 | it4 | path | CUT pan: drops fall in, water flows into the drain pipe | labels DRAIN PAN, DRAIN LINE | drips |
| 8 | 31.0-38.3 | near | the trap | CUT big clear U-trap: water seal, red suction arrow blocked | "U-SHAPED TRAP", label WATER SEAL, "THE FAN CAN'T SUCK AIR" | flow, deny |
| 9 | 38.3-41.2 | then2 | out | CUT the stub outside dripping | "OUT THROUGH THE WALL" | drips |
| 10 | 41.2-47.8 | but | stake | CUT trap: algae + dust grow, flow stops, water backs up the leg | "ALGAE + SLIME", "IT CLOGS" | squelch, deny |
| 11 | 47.8-53.4 | water6 | failure | CUT attic: pan fills and overflows; CUT below: stain spreads on the ceiling, drips + drywall bits fall (rigid) | "THE PAN OVERFLOWS", "THROUGH YOUR CEILING" | drip, splash, crumble |
| 12 | 53.4-61.3 | so2 | the fix | CUT attic: aux pan + secondary line pop in gold, water in the aux pan lifts the float, LED red, blower stops on "off" | "A BACKUP", labels BACKUP PAN, SECOND DRAIN LINE, FLOAT SWITCH; "SHUTS THE AC OFF" | ping, click, power-down |
| 13 | 61.3-69.7 | heres | loop closes | CUT the window: the backup line glows gold and drips onto the sill | "THE WARNING DRIP", "OVER A WINDOW", "MAIN DRAIN CLOGGED" | drips, deny |
| 14 | 69.7-73.0 | a11 | homeowner fix | CUT trap: vinegar poured in the cleanout, algae shrink, the backed-up water drains | "A LITTLE VINEGAR", "OR CALL A PRO" | pour, flow |
| 15 | 73.0-76.1 | follow | CTA | pull-out of the house wall | "FOLLOW" + "MORE HIDDEN PARTS OF YOUR HOME"; "NEXT: ..." last 2 s | ping |

Gates: hook moves in frame 1 (camera push + falling drops); no counter (no spoken number: "several gallons" shown as jugs, no digits); no dead air > 1.2 s (pauses capped at 0.28 s).
Blender power-ups: hdri forest (light only; sky = emission card), glare, particles (dust in the air handler before the clog), rigid body (6 drywall bits fall through the soaked ceiling, baked), Geometry Nodes scatter (lawn tufts), Cycles. Mantaflow not used: drops, a thin pan layer and a trap seal; a liquid sim would not read at this scale. Shake (upgrade.json, laptop only): hook 0-2 s (real-world exterior), ceiling failure 52.4-53.4 s.
