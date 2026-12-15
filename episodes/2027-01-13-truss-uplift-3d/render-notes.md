# render-notes: truss-uplift-3d (3d-138)

## Scene
- 1 unit = 1 m, 30 fps, 1080x1920, 2317 frames (77.23 s = VO 75.98 s + 0.25 s offset + 1.0 s tail). Run from the episode folder: `blender -b -y -P build_scene.py -- --save scene.blend [--stills ...] [--anim --out frames]`. The scene builds in about 3 s; the rigid bake (frames 143-1903) takes about 10 s on CPU.
- Two sets, far apart so no shot sees the other:
  - **A** (origin): a one-story ranch house cut across the roof trusses (section plane y = 0), winter night (snowy lawn, snow on the shingles, snow falling, pines and neighbours with lit windows).
    - 17 Fink (W) trusses 24" o.c. sharing one mesh (2x4 chords, webs, gusset plates on both faces). The deformation is one shape key "Uplift" on the shared mesh: the bottom chord bows up as a parabola (0 at the inner wall faces, 0.50 m at mid-span) and the peak rises 0.30 m with straight top chords. That is about x20 exaggerated; timeline.js shows "EXAGGERATED" during beats 10-11. The same rule drives the ceiling drywall (split at the partition), the insulation, the roof covering and the gable.
    - The front (hero) truss has object-linked materials: gold on beats 3, 5 and 20; the bottom chord glows gold on "bottom board" then orange (warm, dry) and the top chords cyan (cold, damp), with a multiply tint so the hue survives AgX + bloom. The other trusses get a light version of the colour code.
    - Two bearing exterior walls (siding, sheathing, pink batts, drywall, double top plate, windows), a non-bearing partition in the middle (glows cyan on beat 6), dark gap void over the partition top that grows with the uplift, red crack edges in the hook.
    - Beat 5: the trusses drop onto the walls in four groups (keyed gravity drop with a bounce, hero last), the roof covering drops in, bearing pads glow gold. Beat 7: the insulation grows from the ceiling (scale + scatter density keyed). Beats 8-9: inward orange arrows on the bottom chord, outward cyan arrows on the top chords. Beat 10: a white wireframe ghost of the rest truss shows the change. Beat 11: a gold measuring bar at the bowed middle.
    - Beat 14-15: summer (day HDRI, lawn, snow hidden), the truss settles back and the crack closes.
  - **B** (0, 0, -3000): corner macro at the partition (room side). Ceiling drywall, bottom chords and insulation ride one "lift" empty; the gap is 5.5 cm at full (half an inch shown about x4).
    - Paper tape: the wall leg stays, the ceiling leg rides the ceiling edge, torn fibres show once it tears; dark shadow strip behind the gap.
    - Beat 4: a floating caulk gun (no hands, no brand) runs a bead along the corner; the bead is a wall half + ceiling half + a web that necks as the gap opens and disappears on the tear (also beat 16).
    - Beat 12: x-ray from below (drywall alpha 0.22 with a cyan tint, chords alpha 0.45), gold screws in every chord row.
    - Beat 18: the 16-inch band next to the wall glows gold, the 24 screws in the band spin out and vanish, then the chords lift while the "Flex" shape key keeps the drywall edge down: the drywall bends in a smooth curve and the tape stays whole.
    - Beat 19: a slotted clip on the section face of the partition top plate; the nail head rides the chord up and down in the slot while the plate stays.
- No people, hands, brands or numerals in 3D.
- Camera rotation is baked; label anchors are projected analytically and match `world_to_camera_view` (`PROJ check` in the log).

## fx power-ups used
- **hdri**: `snowy_field` (moonlit snowfield, deep blue starry sky) for every winter shot (0.40, 0.05 for Set B), `kloofendal_48d_partly_cloudy_puresky` for the summer beats 14-15, mixed per frame.
- **glare**: bloom on the colour-coded chords, gold truss, bearing pads, band, screws, lamps, neighbour windows.
- **particles**: falling snow (16k, pre-rolled from frame -520, hidden in indoor beats), orange heat specks rising from the rooms (beat 8), cyan damp specks rising into the top chords (beat 9), drywall dust at the corner on each tear (4 emitters).
- **rigid + bake**: 24 drywall/paint chips (two batches: beat 2 tear and beat 16 tear), kinematic until the tear, then they fall down the wall onto the floor (passive floor + wall colliders). Cache in the .blend/memory only.
- **scatter** (Geometry Nodes): insulation fluff on the insulation top in Set A (density keyed with the growth) and Set B, snow clumps on the lawn (winter only), pines on the far ground.
- **Cycles** for everything (final 24 spp, adaptive 0.03, OptiX denoise, motion blur off, AgX Medium High Contrast). EEVEE not used.
- **Mantaflow: none** (PLAN: no water shot).
- **Shake** (`upgrade.json`): hook burst 2.3-2.9 s (0.6) and the beat-16 tear 60.85-61.35 s (0.55), THE_CLOSEUP. Camera Shakify is not installed in the cloud (`[fx] shake skipped`), so it applies on the laptop.
- **Extensions**: none load in the cloud (extensions.blender.org blocked). The scene does not depend on them; no bolts (the gusset plates and clip nails are modelled).

## Textures (polyhaven.txt, all fetched OK with ph-fetch; ambientCG blocked in the cloud: 403, not used)
| Texture | Used for |
|---|---|
| rough_wood | truss lumber, framing, chords (warm-graded, brightened) |
| metal_plate_02 | gusset plates |
| plywood | roof + wall sheathing, gable |
| grey_roof_01 | shingles, neighbour roofs |
| snow_02 / snow_03 | roof snow / ground snow, bush caps |
| leafy_grass | summer lawn |
| weathered_plank_siding | siding, neighbours |
| painted_plaster_wall | wall + ceiling paint (Set A and B) |
| wood_planks_grey | floors (warm tint) |
| brushed_concrete | foundation walls, footings |
| excavated_soil_wall | soil section |
| gravel_floor | crawl space |
| snowy_field, kloofendal_48d_partly_cloudy_puresky | HDRIs |
- Procedural: blown-in + batt insulation, glows, arrows, caulk, caulk gun, screws, tape, clip (galvanized), furniture.

## Check stills (cloud CPU, Cycles 25 %, 8 samples; checks/ keeps the final 8)
- **Final 8:** 75 hook (ceiling peels off the partition), 330 caulk gun filling the crack, 898 warm bottom chord + heat specks, 1228 the bowed truss over the white rest ghost, 1426 the crack with the cyan wall that stays, 1501 summer day, 2083 the drywall bending in the screw-free band, 2206 the slotted clip.
- **Rounds:** 7 rounds (about 75 stills, every one looked at). Fixed after looking:
  - Insulation fluff was scattered on every face: blobs poked through the ceiling in the macro and covered the hero chord. Fluff now sits on separate top-only cards.
  - The bow did not read in the wide (and the gap over the partition showed the same-coloured back wall): bigger exaggeration (0.30 -> 0.50 m), dark gap void, white rest ghost on beat 10, closer front-on camera.
  - Colour code washed to white under AgX + bloom: lower emission plus a multiply tint on the wood; hero strong, other trusses light.
  - Corner macro was too far and too flat: closer, near ceiling level; gap 4 -> 5.5 cm, dark strip behind it.
  - Caulk gun was end-on / out of frame: re-aimed, 1.35x, camera moved; bead range shortened so it covers the visible crack.
  - X-ray screws were tiny white dots: view from below, bigger screws, saturated gold.
  - Damp specks spawned above the roof (fireworks in the sky): emitter moved under the top chords, fewer, dimmer.
  - Hook and summer framings tightened (house fills the width); beat 11 reframed after the ghost made it messy (ghost now beat 10 only).
  - Name clash (`_fill`) and Set B parenting offsets (meshes in world coords) fixed in the first build.

## Render time
- Cloud CPU (4 cores): 3-7 s/frame at 25 %/8 spp.
- Laptop GPU (OptiX), 100 %/24 spp: expect about 4-9 s/frame, about 2.5-6 h for 2317 frames. Heaviest: wide winter shots (16k snow instances + pine/clump scatter) and Set B (fluff scatter 900/m²).

## Still open (laptop: check at 50-100 % before the full render)
1. Hook frame 1: the camera and snow move from frame 1, the heave starts at 0.3 s.
2. Beat 2 corner tear (169-180) reads but is a thin line at 25 %; check at 100 % that the torn fibres and chips show.
3. Beat 12 x-ray: reads as a cyan ceiling with gold screw dots; if weak at 100 %, raise screw emission (2.4) or the chord alpha.
4. Rigid chips land out of frame (floor 2.4 m below); they only show while falling past the crack.
5. Bed/vanity props are simple boxes; pines are cone stacks (far only).
6. Captions: 51 shown, 43 dropped as title/label duplicates (long two-line titles). Check the filmstrip for gaps.
7. If the laptop re-runs `retime-whisper.py`, re-run build_scene.py (cues + anchors) and timeline.js before the render.

## Typography (timeline.js)
- **Labels:** 6 tracked (TRUSS, INSIDE WALL, BOTTOM BOARD, TOP BOARDS, DRYWALL SCREWS, SLOTTED CLIP); 0 skipped, 0 outside x 60-950 / y 200-1500.
- **Text:** 0 titles/counters outside the safe box; every title passes a width/height fit check. Counters only for spoken numbers: 1/8 -> 1/2 INCH+ on "half", "NO SCREWS: 1 -> 16 IN" on "sixteen". REF device: red X "SCREWED TIGHT" vs gold check "FLOATING"; red X on "FILLING IT NEVER WORKS", gold check on "USUALLY NOT STRUCTURAL"; "EXAGGERATED" tag on beats 10-11.
- **Ending:** "FOLLOW" + "MORE HIDDEN PARTS OF YOUR HOME", "NEXT: WHY YOUR HOUSE POPS AT NIGHT" (1 line) over the last 2 s, fade.
- **Name check:** every `C.`/`EV.`/`B()`/anchor name used in timeline.js exists in timeline.json (33 C, 29 EV, 19 B, 6 anchors, none missing).
- **SFX:** new foley from `node synth_sfx.js` (21 files in sfx/); ui-* from the laptop UI kit; pad bed looped.
