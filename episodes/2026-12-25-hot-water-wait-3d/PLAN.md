# PLAN: hot-water-wait-3d (3d-112), "Every time you wait for hot water, you're pouring out cold water that was sitting in your pipes."
VO take 1 72.72 s (235 words, one take, no pauses capped), offset 0.30 s, video ~74.0 s, 30 fps, 1080x1920. Cues = words of the take (timeline.json `cues`; auto names = word, word2, word3 for repeats).
Sets (1 unit = 1 cm; generic house, no brand, no numerals in 3D, no people):
- H (x = 0): a one-storey house cut open at the front (x-ray): utility room with a tank water heater + recirculation pump at -x, living room, bathroom (shower + vanity) at +x. The hot line (clear x-ray tube, water inside coloured by temperature: blue cold -> red hot) runs along the back wall from the heater to the shower; the cold line (clear, blue) runs beside it. Under the vanity (farthest sink) a crossover valve links the two. Timer on the pump, button by the shower.
- G (x = 3000): dark studio floor; gallon jugs rain down and pile up (rigid) for the 3,650-gallon stake.
- P (x = 5000): two upright x-ray pipes, short + narrow vs long + wide, the hot front climbs both at the same flow.
- V (x = 7000): the crossover valve cut open: hot port, cold port, thermostatic element + plunger; cool water crosses, then the element swells and the plunger closes.
Colours: blue = cold water, red = hot water, purple = lukewarm, gold = labels / the fix, orange = heat lost.

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-5.4 | every / pipes | HOOK: claim, moves in frame 1 | H shower close, handheld (0-1.8 s): cold (blue) water pours from the head; pull back to the pipe in the wall | "YOU'RE POURING OUT COLD WATER" style claim: "COLD WATER FIRST" | shower spray, whoosh |
| 2 | 5.4-10.5 | the / it | STAKE | G: gallon jugs rain down and pile up (rigid) | counter "3,650+ GALLONS" -> "A YEAR" | jug thuds, tick |
| 3 | 10.5-13.8 | your2 / house | far apart | H wide oblique: heater at one end, shower at the other | labels WATER HEATER, SHOWER | whoosh |
| 4 | 13.8-18.4 | between / full | the long pipe | H dolly along the back wall: the hot line, full of (blue) water | label HOT WATER PIPE; "ALWAYS FULL" | flow tick |
| 5 | 18.4-23.4 | after / down | it cools | H pipe close: flashback, the pipe glows red, stops, fades to blue | "IT COOLS DOWN" | hiss down |
| 6 | 23.4-31.1 | so / first | push it out | H heater close: tap opens, the red front leaves the heater; dolly follows the front pushing blue water toward the shower | "CAN'T SEND IT STRAIGHT"; "PUSH THE COLD OUT FIRST" | rush, gurgle |
| 7 | 31.1-35.6 | thats / hot5 | what you feel | H shower close: spray goes blue -> purple -> red, steam at "hot" | "COLD" / "LUKEWARM" / "HOT" | spray, ping |
| 8 | 35.6-38.6 | the7 / wait2 | size | P: short narrow fills fast, long wide fills slow | "LONGER + WIDER = LONGER WAIT" | ticks |
| 9 | 38.6-45.3 | the10 / it4 | the fix | H heater close: pump spins, water starts moving early | "THE FIX: A LOOP"; label PUMP | motor hum |
| 10 | 45.3-50.3 | many / trick | no return pipe | H vanity cut open: hot + cold lines, the valve between them | red "NO RETURN PIPE"; label BYPASS VALVE | tick, pop |
| 11 | 50.3-57.9 | while / closes | cross + close | V: cool water crosses into the cold line and back; red water arrives, element swells, plunger closes | "BACK TO THE HEATER"; "IT CLOSES" | flow, click |
| 12 | 57.9-61.2 | now / faucet | payoff | H vanity tap: hot (red) at once | "ALREADY HOT" | spray, ping |
| 13 | 61.2-64.9 | some / shower3 | controls | H: timer dial turns on the pump, then the wall button lights | labels TIMER, BUTTON | tick, beep |
| 14 | 64.9-69.5 | left / nobody | caveat | H wide: pump running, heat (orange) rises off the whole pipe | red "WASTES ENERGY" | hum, hiss |
| 15 | 69.5-74.0 | how / comments | CTA | H shower, warm morning light, pull-out | question "HOW LONG DO YOU WAIT?" + "TELL ME IN THE COMMENTS"; "NEXT: THE CAP IN YOUR YARD" last 2 s (next row 3d-97 sewer-cleanout-3d) | pop + ping, pad out |

Gates: hook moves in frame 1 (handheld + spray); stake in sentence 2 (3,650+ gallons a year); spoken numbers on screen: 3,650+ (counter, EPA "more than 3,650"); no dead air > 1.2 s (longest VO gap 0.40 s); camera cuts every 2-6 s.
fx: hdri (interior, light only), glare (hot water glow, button), particles (rain = shower spray), rigid (gallon jugs), scatter (dust on the utility floor), Cycles. Mantaflow not used (water inside the pipes reads better as coloured segments + beads). Shake: opener 0-1.8 s only (upgrade.json).
