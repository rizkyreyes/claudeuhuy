# PLAN: microwave-hot-spots-3d (3d-116), "The middle of your microwave turntable is the one spot that never moves."
VO take 1 75.04 s (234 words, one take, no pauses capped), offset 0.30 s, video ~76.4 s, 30 fps, 1080x1920. Cues = words of the take (timeline.json `cues`; auto names = word, word2, word3 for repeats).
Sets (1 unit = 1 cm; generic microwave, no brand, no numerals in 3D, no people):
- K (x = 0): a countertop microwave at real size in a kitchen; top, door and right side fall away (rigid) at "inside" to x-ray the cavity: glass turntable, bowl of soup, waveguide cover. The standing-wave pattern is shown as fixed glowing blobs (red = hot spot, blue = cold spot, ~6 cm grid). The soup surface is a grid of ~100 tiles whose colour is the heat each tile has really collected from that pattern as the turntable turns (computed per frame: I = sin^2(kx) sin^2(ky), the centre is a cold node).
- S (x = 1000): a turntable-free oven with a spinning metal stirrer fan at the top; the hot/cold blobs drift as it turns.
Colours: blue = cold spot, red/orange = hot spot, gold = paths / labels, green = bacteria (stylised dots), cyan = microwaves.

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-7.5 | the / bowl | HOOK: claim, moves in frame 1 | K: handheld push-in (0-1.8 s) to the lit microwave; bowl dead centre on the turning plate; gold pin on the axis | "THE SPOT THAT NEVER MOVES"; small gold dot at the centre | hum, beep |
| 2 | 7.5-14.9 | inside / forth | microwaves bounce | K: top + door + side fall away (rigid); cyan wave beads zig-zag off the metal walls from the waveguide | counter-free "2.5 BILLION TIMES A SECOND" | clatter, buzz |
| 3 | 14.9-19.2 | they / wave | standing wave | K top-down: the waves lock into a fixed grid of glowing blobs | "STANDING WAVE" | whoosh, lock |
| 4 | 19.2-24.8 | where2 / all | hot + cold | K oblique: hot blobs pulse red, cold blobs blue | "HOT SPOT" / "COLD SPOT" labels | sizzle, tick |
| 5 | 24.8-29.4 | those / put2 | few inches | K top close: ruler between two hot blobs | "A FEW INCHES APART" | tick |
| 6 | 29.4-33.9 | thats2 / next | the problem | K top: turntable stopped, soup tiles heat into a patchwork (scorch + cold) | red "SCORCH" / cyan "COLD" | sizzle |
| 7 | 33.9-40.0 | the7 / merrygoround | the fix | K oblique: plate turns, gold path circles for points at 2/4/6 cm, soup heats more evenly | "THE FIX: IT TURNS" | ping |
| 8 | 40.0-48.2 | but / pattern2 | the centre | K top close: the path circles shrink to a dot at the centre; the centre tile stays blue | red "NO TRAVEL" | deny |
| 9 | 48.2-55.0 | so / over2 | push to the edge | K top: bowl slides out to the rim; every tile sweeps hot + cold; soup turns evenly orange | gold "PUSH IT TO THE EDGE" | slide, ping |
| 10 | 55.0-60.5 | then / spots3 | stir + stand | K close: spoon stirs, colours even out (heat spreads), oven off | "STIR + STAND" | clink, tick |
| 11 | 60.5-65.9 | that3 / survive | stake | K close: a centred bowl's cold middle with green bacteria dots | red "COLD SPOTS = BACTERIA" | deny |
| 12 | 65.9-72.3 | some / instead | the stirrer | S: no turntable; a metal fan spins at the top, the blob pattern drifts | label STIRRER | fan whir |
| 13 | 72.3-76.4 | where5 / comments | CTA | K: kitchen pull-out, bowl at the edge, steam | question "WHERE DO YOU PUT YOUR PLATE?" + "TELL ME IN THE COMMENTS"; "NEXT: WHAT'S IN A MICROWAVE" last 2 s (next row 3d-90 microwave-magnetron-3d) | pop + ping, pad out |

Gates: hook moves in frame 1 (handheld + turning plate); stake in the hook (your bowl sits on the one spot that never moves) and sentence "USDA warns cold spots are where harmful bacteria can survive"; spoken numbers on screen: "2.5 BILLION" (said "two and a half billion"); no dead air > 1.2 s (longest VO gap 0.44 s); camera cuts every 2-6 s.
fx: hdri (interior, light only), glare (blobs, heat tiles), particles (steam off the hot soup), rigid (microwave shell parts fall), scatter (crumbs on the counter), Cycles. Mantaflow not used (the soup heat map is computed, not simulated). Shake: opener 0-1.8 s only (upgrade.json).
