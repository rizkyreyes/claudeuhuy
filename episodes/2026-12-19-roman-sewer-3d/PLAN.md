# PLAN: roman-sewer-3d (3d-119), "Rome has a sewer about two and a half thousand years old, and parts of it still carry water today."
VO take 1 75.92 s (233 words, one take, no pauses capped), offset 0.30 s, video ~77.2 s, 30 fps, 1080x1920. Cues = words of the take (timeline.json `cues`, n-th occurrence = word+n).
Five small sets, real centimetres, illustrative (no people, no animals, no brands, no text in 3D):
- TUN (x = 0): the great drain, a vaulted stone tunnel along +Y (cut open at y = 0, camera at -y), glowing water in the channel; above it fill soil, a paved street and two simple Roman buildings. Before the vault cue the same set shows the open channel with two little footbridges.
- VAL (x = 40000): the Forum valley between two hills, streams running down into it, then a channel cut from the valley to the Tiber (river at +x).
- LAT (x = 80000): an aqueduct on arches feeding a fountain basin; its overflow runs under a public latrine (long stone bench, 8 keyhole seats, no dividers), drop shaft into a small sewer below; front gutter + sponge on a stick.
- INS (x = 120000): a 3-storey apartment block cut open over a street with the sewer under it and NO pipe between them; a chamber pot tips at the top window.
- OUT (x = 160000): the outlet arch in the Tiber bank wall + a street drain grate above; the river rises and pushes back in.
Colours: cyan = water, gold = labels / the Roman fix, red = danger / waste, brown beads = waste.

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-6.5 | rome | HOOK: claim, moves in frame 1 | inside TUN: low dolly backwards along glowing water under the stone vault, ribs of voussoirs passing (handheld, light) | counter "2,500 YEARS OLD" at "half"; "STILL CARRIES WATER" at "water" | water flow bed, whoosh, stone thud |
| 2 | 6.5-14.4 | its / waste | name + stake | camera rises out through the cut face: vault, soil, street, buildings in section; at "waste" red/brown beads join the flow | "CLOACA MAXIMA" pop at "cloaca", "THE GREATEST DRAIN"; red "WATER AND WASTE" | whoosh, pop, deny thud |
| 3 | 14.4-19.5 | forum / hills2 | why: valley | VAL wide: two hills, the Forum low between them; cyan streams run down both slopes and pool in the valley | labels FORUM, HILLS (tracked) | trickle, drips |
| 4 | 19.5-25.4 | so / tiber | first fix | a channel cuts from the valley to the river (dust), the pooled water drains along it into the Tiber | counter "6TH CENTURY BC" (spoken), label TIBER | shovel scrapes, gush |
| 5 | 25.4-28.4 | at / bridges | open channel | TUN cut face, open stone-walled channel, two small stone footbridges pop over it | "OPEN CHANNEL" | stone clacks x2 |
| 6 | 28.4-32.2 | later / top | covered | voussoirs drop in from both sides and lock the keystone; fill soil rises, street paving + buildings pop on top | label STONE VAULT; "CITY ON TOP" | stone clicks timed, thump |
| 7 | 32.2-36.3 | ancient / hay | size proof | gold ghost hay wagon (no animal) slides into the tunnel section and fits | "BIG ENOUGH FOR A HAY WAGON" | whoosh, wood rumble, ping |
| 8 | 36.3-40.4 | then / flowing | aqueduct | LAT wide: arches march in, cyan beads flow along the top channel into the fountain basin, basin brims and overflows | "NEVER STOPPED FLOWING" | trickle, splash |
| 9 | 40.4-47.9 | their / walls | latrine | overflow pipe leads into the latrine room (front wall cut): long stone bench, 8 keyhole seats pop gold in a row at "side"; ghost divider walls appear and get struck off red at "no walls" | "PUBLIC TOILETS", "NO WALLS" (red) | 8 ticks, deny thud |
| 10 | 47.9-52.5 | under / sewer | flush | camera drops under the bench: water runs along the channel under the seats, down the drop shaft into the sewer below | label RUNNING WATER (tracked) | flow, gush |
| 11 | 52.5-56.8 | at2 / stick | gutter + sponge | front gutter with thin water; the sponge on a stick dips and rinses | labels GUTTER, SPONGE ON A STICK | drip, splash |
| 12 | 56.8-63.2 | but / street | danger | INS: apartment block cut open, sewer under the street; red dashed gap + X between the block and the sewer at "weren't connected"; chamber pot tips at the top window, brown beads fall to the street | "NOT CONNECTED" red | deny thud, ceramic clink, splat |
| 13 | 63.2-67.8 | and / city | flood | OUT: river rises over the outlet, beads flow backwards into the arch and up out of the street grate, street floods; short shake | "THE RIVER PUSHED BACK" red | rumble, gush, stinger |
| 14 | 67.8-72.4 | one / them | story beat | inside TUN: a small flat boat with a lantern glides on the water (no person shown) | "BY BOAT" | water lap, wood creak |
| 15 | 72.4-77.2 | would | CTA | LAT: slow pull-out along the row of 8 seats, warm light, fade | question title "TOILET WITH NO WALLS?" + "TELL ME IN THE COMMENTS"; "NEXT: THE TANK ON YOUR HEATER" last 2 s (next row 3d-83 expansion-tank-3d) | pop + ping, pad out |

Gates: hook moves in frame 1 (camera already dollying); answer/stake in sentence 2 ("without it ... water and waste"); spoken numbers on screen: 2,500 YEARS, 6TH CENTURY BC; no dead air > 1.2 s (longest VO gap 0.99 s after "waste."); camera cuts every 2-6 s.
fx: hdri (sunset light, background off: city HDRI shows modern buildings), glare (glowing water, gold labels), particles (dust from the channel dig, rain-like spray at the flood), rigid (the struck-off divider walls fall), scatter (cypress + rocks on the valley hills), Cycles. Mantaflow not used (thin water reads better as beads). Shake: opener 0-2.4 s and the flood 64.4-65.8 s only (upgrade.json).
