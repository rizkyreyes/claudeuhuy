# PLAN: roman-concrete-3d (3d-125), "Roman concrete heals its own cracks."
VO = 7 Dec take 1 (74.95 s, question CTA) patched 14 Dec to the Rizky 10 Dec open-loop format: 2 short lines recorded separately and spliced at silences
(promise "Stick around for the one thing modern concrete hides inside." after sentence 2; "Follow for more of what's hiding inside the things we build." replaces
"Would you trust Roman concrete for your driveway? Tell me in the comments."), all pauses capped at 0.26 s -> 75.96 s, 215 words. Offset 0.30 s, video 77.16 s.
Originals in assets/vo/*.orig. Word times = ElevenLabs alignment (whisper model download stuck in the cloud). The loop closes at "Modern concrete hides steel bars inside."
Sets: (H) Roman harbor pier in a sea section x = 0; (M) modern reinforced seawall x = 1500; (B) hero cut block x = 3000; (K) hot-mix trough + volcano x = 4500; (L) lab cylinders x = 6000.
Colours: red = crack/danger, gold = lime clasts / the heal, cyan = calcium-rich water + sea crystals, blue = water, orange = heat/rust, green = OK.

| # | t (s) | cue word | job | hero (3D) | type on screen | SFX |
|---|---|---|---|---|---|---|
| 1 | 0.0-3.0 | roman | HOOK: claim | push in on a cracked Roman block; white calcite crystals grow along a red crack and seal it, gold ring | "IT HEALS ITS OWN CRACKS" slam | crack, crystal shimmer, ping |
| 2 | 3.0-8.2 | thats | stake/proof | CUT wide: Roman pier standing in the sea (cut section shows it underwater), push to the waterline | counter "2,000 YEARS", label ROMAN HARBOR PIER | waves, impact |
| 3 | 8.2-11.6 | while | stake | CUT modern seawall: red cracks run, chunks break off into the sea (rigid) on "crumble" | "MODERN: DECADES" (red) | crack, splash thuds, deny |
| 4 | 11.6-15.6 | stick | open loop | push on the modern wall, cyan scan rings sweep its face | "WHAT'S HIDING INSIDE?" | whoosh, scan pings |
| 5 | 15.6-19.9 | the3 | recipe | CUT trough: lime chunks drop, water pours, volcanic ash drops; the volcano crater glows on "volcanic" | labels LIME / WATER / VOLCANIC ASH; "ASH FROM NEAR NAPLES" | thuds, pour, rumble |
| 6 | 19.9-26.5 | inside2 | the clue | CUT macro on the block's cut face: white lumps glow gold | "WHITE LUMPS OF LIME", "MIT, 2023", "THE SECRET" | pop, impact |
| 7 | 26.5-33.6 | the5 | hot mixing | CUT trough: quicklime drops, water pours, the mix glows orange + steam (particles); lumps stay white (gold ring) | "QUICKLIME", "IT GETS HOT", "NEVER FULLY DISSOLVED" | sizzle, hiss |
| 8 | 33.6-45.9 | years2 | the heal (payoff 1) | CUT block macro: a red crack runs into a lump; blue water seeps in, the lump shrinks; cyan calcium water; calcite crystals grow across, gold ring on "sealed" | "YEARS LATER", labels LIME LUMP, CALCITE CRYSTALS; "CRACK SEALED" | crack, drip, crystal shimmer, ping |
| 9 | 45.9-51.9 | in6 | proof | CUT lab: two cracked cylinders with water through them: left seals (green ring), right keeps leaking (red ring) | counter "2 WEEKS", labels WITH QUICKLIME / WITHOUT; "NEVER HEALED" | drips, ping, deny |
| 10 | 51.9-60.4 | in8 | second trick | CUT underwater cutaway of the pier: seawater soaks into the face, cyan platy crystals grow in the pores, gold pulse on "lock" | "A SECOND TRICK", label NEW CRYSTALS; "LOCKED TOGETHER" | underwater bed, shimmer, impact |
| 11 | 60.4-70.2 | modern3 | loop closes + stake | CUT modern wall: cover cut away, steel bars glow; water reaches them, they rust and swell; red cracks; the cover splits off | "STEEL BARS" (loop answer), "IT RUSTS", "RUST SWELLS", "SPLITS FROM INSIDE" | clank, hiss, groan, crack, debris |
| 12 | 70.2-72.5 | roman3 | payoff | CUT Roman pier in the sea, gold ring at the top | "NO STEEL TO RUST" | ping |
| 13 | 72.5-77.2 | follow | CTA | slow pull-out over the harbor | "FOLLOW" + "MORE OF WHAT'S HIDING INSIDE"; "NEXT: ..." last 2 s | ping |

Gates: hook moves in frame 1 (camera push + crystals by 1.0 s); "two thousand" and "two weeks" shown as counters/titles; "2023" as a title; no dead air > 1.2 s (longest pause 0.26 s after capping).
Blender power-ups: hdri sunrise (light only; the harbor sky is an emission gradient card, no people), glare, particles (steam over the hot mix), rigid body (8 spalled pieces fall off the modern wall, baked), Geometry Nodes scatter (seabed rocks), Cycles. Mantaflow not used: the water is beads seeping through a crack and a wave-bumped sea section; a liquid sim would not read at crack scale. Shake (upgrade.json, laptop only): harbor reveal 3.0-5.0 s, crumble 10.1-11.2 s, split 68.3-69.4 s (real-world/failure shots only, never on the labelled macros).
