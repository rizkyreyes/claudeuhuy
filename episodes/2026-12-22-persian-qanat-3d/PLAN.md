# PLAN: persian-qanat-3d (3d-120), "In the Iranian desert, water flows through tunnels underground, and nobody pumps it."
VO take 1 76.00 s (229 words, one take, no pauses capped), offset 0.30 s, video ~77.3 s, 30 fps, 1080x1920. Cues = words of the take (timeline.json `cues`; auto names = word, word2, word3 for repeats).
Sets (1 unit = 1 cm, illustrative, NOT to scale, no people, no animals, no brands, no text in 3D):
- MAIN (x = -7000..7000): desert cross-section cut at y = 0 (camera at -y). Mountain foot at -x, alluvial fan sloping to fields + a mud-brick village at +x. Aquifer (cyan glow) under the mountain foot, mother well + windlass at x = -3600, gently sloping tunnel (y 0-140) to the daylight point near the fields, shafts every 700 with crater (spoil) rings on top. Front cap (desert in front of the cut) only appears for the sky shots.
- WHAT-IF (x = 20000 / 24000): two short tunnel blocks: STEEP (tilted, fast red water, roof chunks fall = rigid body) and FLAT (level, still grey-green water).
- DEEP (x = 40000): a very tall soil column cut open around a deep shaft (Gonabad mother well, > 300 m) for a dive down.
- PLAIN (x = 80000): huge flat desert with dunes; one long line of crater rings receding to the mountains (Gonabad) + many parallel lines for "tens of thousands".
Colours: cyan = water, gold = labels / the Persian fix, red = danger / what-if, white dashed = ground line.

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-5.9 | in / pumps | HOOK: claim, moves in frame 1 | low over the sand past a crater ring (handheld 0-1.8 s), camera drops to the cut face: the glowing water tunnel under the desert | "WATER UNDER THE DESERT" at "underground"; red "NO PUMPS" at "nobody" | wind bed, whoosh, flow |
| 2 | 5.9-11.0 | theyre / existed | name + stake | wide cutaway: mountains -> tunnel -> fields + village; at "never" the village + fields turn red ghosts, back at "around" | "QANAT" slam; red "NO QANAT, NO TOWN" | impact, deny thud |
| 3 | 11.0-16.6 | around / mountains | where the water is | mountain foot, the aquifer under it glows cyan at "hiding" | counter "3,000 YEARS AGO"; label GROUNDWATER | ping, trickle |
| 4 | 16.6-21.8 | so / well | mother well | windlass pops up, the well is dug top-down (dust), bucket bobs | "MUQANNIS" (gold); label MOTHER WELL at "mother" | scrape x3, dirt, creak |
| 5 | 21.8-29.8 | but / mountains2 | the trick: dig toward it | red ghost bucket lifts water up the well, struck (red); cut to the fields end: the tunnel is dug from the daylight point back toward the mountains, shafts open as the front passes (dust, crater rings) | red "NO LIFTING"; "FROM THE FIELDS"; gold arrow "BACK TO THE MOUNTAINS" | scrapes timed to the front, dirt thumps |
| 6 | 29.8-39.5 | the8 / fields2 | slope = gravity | gold line along the tunnel floor + white dashed ground line; cyan beads start to run downhill; camera follows to the daylight point; water spills into the field channel, crops grow green | "GENTLE SLOPE"; label GROUND; "ON ITS OWN"; label FIELDS | trickle, flow, gush |
| 7 | 39.5-45.5 | too / there | what if | STEEP block: fast red water, roof chunks fall (rigid, shake); FLAT block: water stops, goes grey-green | red "TOO STEEP", red "TOO FLAT" | rumble, crumble, deny thud |
| 8 | 45.5-51.2 | every / buckets | shafts | gold rings pop on every shaft; white air beads run down a shaft and along the tunnel; a bucket of dirt rides up a shaft and dumps on the ring (dust) | label SHAFT; "FRESH AIR"; "DIRT OUT" | ticks, whoosh, creak, dirt |
| 9 | 51.2-55.4 | from / desert | sky reveal | front cap appears, camera rises to a top-down view: the line of crater rings from mountain to village | "LINE OF CRATERS" | riser, wind |
| 10 | 55.4-59.5 | and7 / it | why underground | oblique: ghost open channel on the surface dries up (vapour beads rise, level drops) while the tunnel below keeps glowing | "SUN CAN'T STEAL IT" | hiss, ping |
| 11 | 59.5-69.0 | one / today | proof | PLAIN: grazing shot along a long line of crater rings (counter 427); DEEP: dive down the > 300 m shaft (counter 300+ M); MAIN outlet: water still runs | label GONABAD; counter "427 SHAFTS"; counter "300+ M DEEP"; "STILL RUNS TODAY" | ticks, riser, flow |
| 12 | 69.0-71.7 | iran / them | scale | PLAIN top-down: dozens of crater lines side by side | "TENS OF THOUSANDS" | impact |
| 13 | 71.7-77.3 | could2 | CTA | slow pull-out of the whole cutaway, golden light, water glowing | question "DIG IT BY HAND?" + "TELL ME IN THE COMMENTS"; "NEXT: THE FRENCH DRAIN" last 2 s (next row 3d-87 french-drain-3d) | pop + ping, pad out |

Gates: hook moves in frame 1 (camera already moving); stake in sentence 2 ("without them, many desert towns could never have existed"); spoken numbers on screen: 3,000 YEARS, 427, 300+ M; no dead air > 1.2 s (longest VO gap 0.56 s after "there."); camera cuts every 2-6 s.
fx: hdri (sunset, light only), glare (glowing water, gold rings), particles (dust at the mother well, dust at the shafts, vapour), rigid (STEEP roof chunks), scatter (rocks + dry shrubs on the dunes), Cycles. Mantaflow not used (thin water reads better as beads). Shake: opener 0-1.8 s and the STEEP collapse ~41.4-42.4 s only (upgrade.json).
