# PLAN: roman-roads-3d (3d-118), "Some Roman roads are over two thousand years old, and people still walk on them."
VO take 1 82.48 s, two sentences spliced out -> 75.93 s (219 words), offset 0.30 s, video ~77.2 s, 30 fps, 1080x1920. Cues = words of the take (timeline.json `cues`, n-th occurrence = word+n).
One model, real centimetres: a Roman road running along +Y through a dry Mediterranean landscape at golden hour, cut open at y = 0 (camera at -y).
Profile (x across): side ditches at x = +-430 (80 wide, 55 deep); agger (earth bank) z 0 -> 40, base +-360, top +-270; kerb stones at x = +-215..235;
statumen (big round stones) z 40 -> 70; rudus (crushed rock + lime, grey-white) z 70 -> 92; nucleus (gravel + sand, tan) z 92 -> 110; paving (polygonal basalt blocks, Voronoi cut) z 110 -> 128, crowned +7 cm at the centre.
A second small set at x = 6000: a modern street section (asphalt 10 cm on a thin base on clay) for the water / pothole beat.
Colours: cyan = water, gold = the Roman fix / labels, red = damage, white = sight line.

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-5.6 | some | HOOK: claim, moves in frame 1 | low golden-hour dolly over worn basalt paving with two cart-wheel grooves, umbrella pines + cypress along the road, road runs to the horizon (handheld, light) | "2,000 YEARS OLD" slam at "thousand" | wind bed, whoosh, stone thud |
| 2 | 5.6-10.0 | the / layers | answer in sentence 2: it's the layers | camera rises and swings to the cut face: earth in front drops away (section), the 5 layers flash gold bottom -> top on "layers" / "buried" | "IT'S THE LAYERS" | whoosh, 5 ticks rising |
| 3 | 10.0-17.0 | every / water | stake: water | cut to the modern street section: rain hits the surface, cyan beads find a crack and seep into the base; base darkens (soft) on "soft"; surface cracks red on "cracks" | "ENEMY: WATER" (cyan) | rain hiss, drip, crack |
| 4 | 17.0-19.4 | potholes | consequence | the softened patch sinks, asphalt chunks fall into the hole (rigid), dust puff; short shake | "POTHOLES" red slam | crunch + deny thud |
| 5 | 19.4-25.2 | first / groma | survey | back to the Roman site, bare ground (no road yet): a groma stands up (pole, cross, four plumb lines with weights swinging); a white sight line shoots along +Y, stakes pop up along it | label GROMA (tracked), "STRAIGHT LINE" | wood knock, string ping, 4 stake ticks |
| 6 | 25.2-30.7 | crews / agger | ditches + bank | section: two ditches carve down (dust), the dug earth rises between them into the agger mound | labels DITCH x2, AGGER (tracked) | shovel scrapes x3, dirt thump |
| 7 | 30.7-32.1 | then | transition | push in on the section face | (caption) | whoosh |
| 8 | 32.1-37.2 | bottom / through | statumen | big round stones drop in row by row; cyan water beads trickle down through the gaps | label BIG STONES; "WATER DRAINS THROUGH" | stone clacks (timed to drops), trickle |
| 9 | 37.2-40.2 | above / lime | rudus | grey-white crushed rock + lime layer pours in and rises | label CRUSHED ROCK + LIME | gravel pour |
| 10 | 40.2-43.8 | then2 / pounded | nucleus | tan gravel + sand fills; a wooden rammer pounds it 3x on "pounded", dust | label GRAVEL + SAND | 3 heavy thumps |
| 11 | 43.8-49.6 | on / puzzle | paving | polygonal basalt blocks drop in, centre first, fitting together; kerb stones lock the edges | label VOLCANIC STONE; "LIKE A PUZZLE" | stone clicks |
| 12 | 49.6-56.4 | surface / ditches | crown | camera to the section front, gold arc shows the crown; rain falls, cyan beads run off the crown to both sides and down into the ditches | "CROWNED" gold / label DITCH | rain, trickle, ping |
| 13 | 56.4-64.1 | most / gravel | MYTH-BUST (REF format) | high wide shot down the road: road splits into 5 equal lengths; 4 of them turn into packed gravel, 1 keeps the stone | "1 IN 5" counter (spoken "one mile in five"), "MOST WERE GRAVEL" | deny thud, 4 swaps, ping |
| 14 | 64.1-72.3 | on2 / wheels | proof: Appian Way | golden-hour low shot on the stone blocks again, slow slide along the cart-wheel grooves | "APPIAN WAY", counter "312 BC" (spoken), label CART-WHEEL GROOVES | wind, soft cart rumble (no people) |
| 15 | 72.3-77.2 | would | CTA | slow pull-out down the road at sunset, pines, fade | question title + "TELL ME IN THE COMMENTS"; "NEXT: THE SINK OUTLET" last 2 s (next row 3d-80 gfci-outlet-3d) | pop + ping, pad out |

Gates: hook moves in frame 1 (camera already dollying); answer ("the layers") in sentence 2 (weekly-review focus); spoken numbers on screen: 2,000 YEARS, 1 IN 5, 312 BC; no dead air > 1.2 s (longest VO gap ~0.9 s after "underneath."); camera cuts every 2-6 s.
fx: hdri (golden-hour sky), glare (gold layer flashes, sight line, water beads), particles (rain on the modern street + on the crown, dust from digging / rammer), rigid (pothole chunks), scatter (pines, cypress, rocks, grass tufts along the road), Cycles. Mantaflow not used (thin water reads better as beads). Shake: opener 0-2.5 s and the pothole 17.2-18.4 s only (upgrade.json).
