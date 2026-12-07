# PLAN: great-wall-china-3d (3d-122), "The Great Wall of China is mostly dirt on the inside."
VO: one ElevenLabs take (77.84 s, 229 words), one whole sentence ("On top, a road up to nineteen feet wide for marching soldiers.") cut at real silences -> 73.48 s, 217 words. Offset 0.30 s, video 74.86 s, 30 fps, 1080x1920. Cues = words of the take (timeline.json `cues`; repeated words get 2, 3...).
Sets (1 unit = 1 m, illustrative, NOT to scale, no people, no animals, no flags, no characters/text in 3D): see build_scene.py header (RIDGE, MAP, FORM, DESERT, RAIN, MING, MORTAR, MICRO, STAMP).
Colours: gold = earth core / the builders' fix / stamp + trace, cyan = reed skeleton + water, red = rain damage / bad brick.

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-3.9 | the / inside | HOOK: claim, moves in frame 1 | push-in on the Ming wall over a green ridge, towers; at "mostly" a 4 m slice lifts out: stone base, brick shell, gold-lit earth core | "THE GREAT WALL IS MOSTLY DIRT" -> "DIRT INSIDE" (gold) | wind, brick slide, crumble, impact |
| 2 | 3.9-6.5 | and / rain | stake | wide ridge, sky darkens, sun drops, rain | red "ITS ENEMY: RAIN" | thunder, rain bed, deny |
| 3 | 6.5-10.5 | all / miles | scale | huge relief, a gold line draws away across it | counter "~13,000 MILES" | whoosh, ticks, ping |
| 4 | 10.5-13.4 | built / years | built over time | line splits into 5 coloured dynasty segments | "DIFFERENT DYNASTIES", counter "2,000 YEARS" | pops |
| 5 | 13.4-16.4 | it / boards | formwork | wooden board frame, posts, ropes | label WOODEN BOARDS | creak, clack |
| 6 | 16.4-20.9 | workers / tight | ram | soil pours in (particles), stone tamper pounds 4x (dust), layer packs to half | "LOOSE SOIL", "POUND", "PACKED TIGHT" | soil pour, 4 thumps |
| 7 | 20.9-26.5 | layer / earth | layers -> wall | 6 more layers drop in, form climbs, boards come off; cut to a tall striped wall with tie marks | "LAYER AFTER LAYER", "SOLID WALL", "RAMMED EARTH" (gold) | thumps, creak, whoosh |
| 8 | 26.5-34.6 | in2 / skeleton | Han desert wall | dunes; cutaway wall builds bottom-up: gravel/clay + reed/twig bundles; reeds glow cyan | "NEAR DUNHUANG", "HAN DYNASTY", labels GRAVEL + CLAY / REEDS + TWIGS, "LIKE A SKELETON" (cyan) | desert wind, thumps/clacks, ping |
| 9 | 34.6-38.0 | parts / later | proof | weathered ruin still standing, dust blowing | "STILL STANDING", counter "2,000 YEARS" | wind |
| 10 | 38.0-43.9 | but / melts | the weakness | bare earth wall in a storm: darkens wet, surface washes off, gullies, top slumps, mud runs | red "RAIN SOAKS IN", "WASHED AWAY", "IT MELTS" | thunder, rain bed, mud slumps, crumble, deny |
| 11 | 43.9-52.3 | so / core | Ming fix | exploded build: earth core, stone foundation rises, brick shells slide in, parapets drop; cut to the section end, core glows | "THE MING WRAPPED IT", labels STONE FOUNDATION / FIRED BRICK / RAMMED EARTH CORE | thud, 2 brick slides, thud |
| 12 | 52.3-59.5 | the12 / soup | mortar + secret | brick courses, lime bed glows, a brick is set and squeezes the bed; bowl of sticky rice soup pours into the lime tub | label LIME MORTAR, "SECRET INGREDIENT", "STICKY RICE" (gold) | thud, riser, soup pour |
| 13 | 59.5-65.8 | a6 / in6 | why it works | x-ray: plain lime (big loose crystals) vs + sticky rice (small tight crystals, gold starch strands); water drops sink left, bead right | labels PLAIN LIME / + STICKY RICE, "SMALL + TIGHT", "STRONGER", "LESS WATER IN" (cyan) | tinks, drips |
| 14 | 65.8-70.3 | some2 / traced | quality control | a brick slides out with a blank stamp cartouche (gold); a cracked brick, gold line traced back to a glowing kiln | label STAMPED, red BAD BRICK, "TRACED BACK" | brick slide, crumble, kiln roar, whoosh |
| 15 | 70.3-74.9 | would / comments | CTA | back on the ridge, the open slice, slow pull-out | "WOULD YOU TRUST IT?" + "TELL ME IN THE COMMENTS"; "NEXT: HOW A TREE CRACKS A HOUSE" last 2 s (next row 3d-96 tree-roots-foundation-3d) | impact, ping, pad out |

Gates: hook moves in frame 1 (push-in) and the claim is on screen at 0.05 s; stake in sentence 2 (rain); spoken numbers on screen: ~13,000 MILES, 2,000 YEARS (x2); longest VO pause 0.48 s; cuts every 2-7 s.
fx: hdri (sunset, light only), glare (glows), particles (rain x2, soil pour, pound dust x4, desert dust, mud), scatter (pines on the ridge), Cycles. Rigid not used (no collapse beat: erosion is a shape key + mud particles); Mantaflow not used (rain = particles). Shake: opener 0-1.8 s and the storm 38-41 s (upgrade.json).
