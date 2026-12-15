# PLAN: bathroom-fan-attic-3d (3d-132, Sun 10 Jan AM), "Your bathroom fan might be blowing every shower straight into your attic."
VO take 1 79.60 s (243 words, 1,252 characters, eleven_v4_turbo / Liam); whisper retime (241/243 matched); 30 pauses capped (0.20 / 0.28 s) -> 73.02 s VO, offset 0.30 s, video 74.24 s.
Ending = open loop + spoken FOLLOW (Rizky 10 Dec format): promise "Stick around for a ten-second check you can do from your yard." closed by "So here's that ten-second check. Turn the fan on, go outside, and find the cap. If the flap opens, your shower is leaving the house. No cap? It may end in your attic."
Set: house cross-section cut at y = -150: bathroom (shower, mirror, vanity), ceiling fan housing (open on the camera side through a notch in the insulation) + blower wheel, joists + insulation, gable attic (rafters, plywood deck, shingles), duct states OK / BAD / LOOSE / insulated, roof cap with a flap; exterior yard shots (siding, lawn, sky card).
Colours: white/cyan = damp air, gold = the right path, red = wrong duct / danger, blue = water, green = flap opens.
Format element (format-scan.md): problem-first right-vs-wrong cutaway.

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-4.8 | your | HOOK: claim | section push-in: steam beads from the shower up through the fan, duct dumps it on the insulation | "BLOWING INTO YOUR ATTIC", label BATHROOM FAN | impact, hiss, fan whir |
| 2 | 4.8-9.2 | up | stake | CUT under the roof boards: dark mold stain spreads | "ROTS THE WOOD UNDER YOUR ROOF" | deny |
| 3 | 9.2-12.1 | stick | open loop | CUT the house from the yard (shake 0.3) | "THE 10-SECOND CHECK" | impact, wind |
| 4 | 12.1-15.0 | above | fan box | CUT ceiling + notch: fan housing | "ABOVE THE CEILING" (note), labels FAN, METAL BOX | tick |
| 5 | 15.0-19.1 | a3 | wheel + air | CUT blower wheel glows; CUT air beads off the mirror into the fan | label BLOWER WHEEL, "WET AIR OFF YOUR MIRROR" | click, whoosh |
| 6 | 19.1-25.5 | that2 | the right path | CUT gold beads along the duct to the roof cap; CUT cap, flap opens | label DUCT, "SHOULD END OUTSIDE", labels ROOF CAP, FLAP | flap tick |
| 7 | 25.5-30.3 | the6 | the code | wide attic, slow push | "AIR SHALL NOT BE EXHAUSTED INTO AN ATTIC" + note "BUILDING CODE (IRC M1501.1)" | impact |
| 8 | 30.3-33.9 | but | wrong: dumps | CUT red duct lying on the insulation, steam out of its end | "IT JUST ENDS UP THERE", label INSULATION, red ring | deny, hiss |
| 9 | 33.9-35.9 | or2 | wrong: loose | CUT duct knocked off below the deck; nail drops (rigid body) | label ROOFER'S NAIL, "KNOCKED LOOSE" | tinks, deny |
| 10 | 35.9-39.3 | on3 | winter | CUT wide section, snow on the roof, blue light | "WINTER NIGHT", "ALMOST AS COLD AS OUTSIDE" | wind |
| 11 | 39.3-46.9 | the10 | condensation | CUT under the deck: steam hits it, droplets, frost grows (scatter crystals), thicker per shower | "WARM, WET AIR", "HITS THE COLD ROOF", label ROOF BOARDS, "WATER", "FROST", "EVERY SHOWER ADDS MORE" | drips, tinks |
| 12 | 46.9-50.2 | when2 | melt + soak | CUT warm sun light, frost shrinks, chunks fall (rigid), drips, wood darkens | "IT MELTS", "SOAKS THE WOOD" | ice crack, drips |
| 13 | 50.2-52.7 | dark | mold | CUT mold spreads across the boards | "DARK MOLD", label MOLD | impact |
| 14 | 52.7-61.6 | even2 | bare duct drips | CUT x-ray duct to the cap, water runs back down; CUT drops fall from the grille; CUT insulated duct swaps in | "EVEN A DUCT THAT GOES OUTSIDE", "CAN DRIP", note "IF IT'S BARE AND COLD", "RUNS BACK INTO YOUR FAN", label GRILLE, "INSULATED" | drips, impact |
| 15 | 61.6-69.1 | so | loop closes: the check | CUT yard (shake 0.25); CUT cap close, flap opens, gold wisps, green ring | "THE 10-SECOND CHECK", "1. FAN ON", "2. GO OUTSIDE", "3. FIND THE CAP", label ROOF CAP, "FLAP OPENS = IT'S LEAVING" | click, flap, ping |
| 16 | 69.1-71.2 | no | no cap | CUT roof without the cap, red ring; CUT attic: duct dumping again | "NO CAP?", "IT MAY END IN YOUR ATTIC" | deny |
| 17 | 71.2-74.2 | follow | CTA | section pull-out | "FOLLOW" + "MORE HIDDEN PARTS OF YOUR HOME"; "NEXT: WHY YOUR HOUSE LOWERS THE WATER PRESSURE" last 2 s; fade | ping |

Gates: hook moves in frame 1 (push-in + steam beads); the only spoken number ("ten-second") is a static title, no counters; no dead air > 1.2 s (pauses capped at 0.28 s).
Blender power-ups: hdri interior (light only), glare, particles (shower steam, bad duct end, loose duct end), rigid body (roofer's nail + 8 frost chunks, baked), Geometry Nodes scatter (frost crystals), Cycles. Mantaflow not used (droplets and drips read better as beads at this scale). Shake (upgrade.json, laptop only): the two yard shots.
