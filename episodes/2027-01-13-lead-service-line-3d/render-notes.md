# render-notes: lead-service-line-3d (3d-137)

## Scene
- 1 unit = 1 m, 30 fps, 1080x1920, 2228 frames (74.25 s = VO 72.90 s + 0.25 s offset + 1.1 s tail). Run from the episode folder: `blender -b -y -P build_scene.py -- --save scene.blend [--stills ...] [--anim --out frames]`. The scene builds in about 3 s and the rigid bake takes about 7 s (CPU).
- Three sets, far apart so no shot sees another set:
  - **A** (origin): an older two-story house on a lawn, with sidewalk, curb, asphalt street and neighbours along the street. The ground is cut on the plane y = 0 along the pipe route.
    - Under the street: the cast-iron water main. Its cut end pokes 4 m out of the face so the main reads side-on, glows cyan, and flow arrows ride it.
    - The corporation stop and gooseneck, then the wavy grey lead line under the parkway to the curb stop and valve box, then under the lawn through the block foundation to the shutoff and meter in the basement.
    - The dashed gold property line on the lawn and down the cut face.
    - The new house across the street gets an orange copper line in 1986.
    - On beat 15 the utility half becomes copper as it grows from the main while the lead shrinks behind it, with dig dust.
  - **B** (0, 0, -6000): macro of the lead pipe cut lengthwise. The axis is vertical, flow runs downward and gravity runs downstream.
    - A grey lead wall with a mineral crust (ochre scale) that grows: shell scale plus Geometry Nodes deposits with animated density and a cyan glow.
    - Lead specks in the lead surface and on the cut edges.
    - Flow and orthophosphate particles.
    - On "chemistry" the water clouds warm.
    - On "crust" a jagged red crack network spreads out from one point (Voronoi shard edges, 6 bands growing in turn). From "down" 15 irregular shards come off in turn, from the crack origin outward (released over about 1 s, each with a slight tilt). The 19 border shards stay, so the hole left behind is ragged. Red specks escape (patch emitter), then on "2014" the whole wall leaches.
  - **C** (0, 0, -3000): a basement corner under a kitchen.
    - The hook starts on a glass of water on the counter, and the floor and cabinets go x-ray on the way down to the lead pipe, which lights red on "lead".
    - The lead pipe comes through the block wall (wiped joint), then the gate valve, elbow, brass meter and house copper.
    - A floating key spins (beat 3). Later it floats in and scratches a silver streak (grows on "scratch", with spark particles).
    - A floating horseshoe magnet touches, slides and falls on "stick" (rigid).
- There are no people, hands, logos, utility names or numerals in 3D. "FLINT, 2014" is text only (timeline.js card).
- The camera rotation is baked, so label anchors are projected analytically. They match Blender's `world_to_camera_view` (`PROJ check` in the log).

## fx power-ups used (and why)
- **hdri**: three Poly Haven HDRIs mixed per set and baked per frame.
  - `kloofendal_48d_partly_cloudy_puresky`: day street/yard. It is rotated so the sun comes from the camera side and lights the cut face.
  - `belfast_sunset_puresky`: the dusk pull-out (beats 19-20), together with a warm low SUN lamp.
  - `industrial_pipe_and_valve_01`: the basement, at 0.1 in the kitchen hook so the counter is not blown out.
  - Set B uses the day sky at 0.04 (a dark studio) plus area lights.
- **glare**: bloom on the glowing main, the gold/red lines, the cyan deposits, the red cracks and specks, and the silver streak.
- **particles**:
  - water flow specks;
  - orthophosphate (a cyan preview on beat 2, then beat 10);
  - red lead specks escaping from the flake patch, plus wall-wide leaching on "2014";
  - dig dust at the street, curb and corp stop (beat 15);
  - dirt when the copper line is laid (1986);
  - silver sparks on the scratch.
- **rigid + bake**: 15 irregular crust shards (34 random Voronoi cells, varied size and thickness, convex hull). Linear damping is 0.999, so they sink at about 1.3 m/s like in water and stay in frame about 2 s. Each is released from kinematic, staggered by distance from the crack origin, after a small inward pop and tilt. The magnet is kinematic on its float/touch/slide path and released on "stick". It falls onto the slab and bounces (passive slab plus an invisible segment-mesh collider for the pipe). Both are in one baked cache (frames 1283-2092, about 7 s). The cache lives in the .blend/memory, and no cache dir is written.
- **scatter** (Geometry Nodes):
  - grass tufts on the lawns;
  - pebbles in the soil cut face;
  - trees on the far ground;
  - mineral deposits on the crust, with the Density socket keyed (0 -> 18/m² while the scale builds).
- **Cycles**: final 24 spp, adaptive 0.03, OptiX denoise, motion blur off, AgX Medium High Contrast.
- **Mantaflow: none** (PLAN): there is no free-water shot. The water is particles plus a faint warm bore volume after "chemistry".
- **Shake**: `upgrade.json` holds only the beat-15 dig burst (56.4-57.2 s, 0.55, THE_CLOSEUP). Camera Shakify is not installed in the cloud (`[fx] shake skipped`), so it applies on the laptop.
- **Extensions**: none load in the cloud (extensions.blender.org blocked). The scene does not depend on them. No bolts and no A.N.T. are used: the section needs exact flat cut faces.

## Textures (polyhaven.txt, all fetched OK with ph-fetch; ambientCG not used: 403 in the cloud)
| Texture | Used for |
|---|---|
| asphalt_02 | street |
| brushed_concrete | sidewalk |
| concrete_floor_worn_001 | curbs, porch, basement slabs |
| concrete_block_wall | foundation + basement walls |
| leafy_grass | lawns, graded greener |
| excavated_soil_wall | soil cut face, with procedural topsoil/clay/subsoil bands |
| brown_mud_dry | road base, graded grey |
| weathered_plank_siding | house + neighbours, three tints |
| red_brick_03 | chimney |
| roof_tiles_14 | roofs |
| metal_plate_02 | lead, desaturated dull grey |
| rusty_metal_02 | cast-iron main, valve box, furnace, darkened |
| rough_wood | joists/sill, kitchen floor (x-ray) |

- `metal_plate` (diamond tread plate) was tried first and replaced by `metal_plate_02`. It is no longer listed.
- Procedural materials are used only for the crust and deposits, copper/brass, glass/water, glows, the key and the magnet.

## Check stills (cloud CPU, Cycles 25 %, 8 samples; checks/ keeps the final 8)
- **Final 8:**
  - 1: hook frame 1, the glass on the counter
  - 425: the main side-on, glowing, with arrows
  - 640: the whole line gold, 3/4 view
  - 1270: the crack network spreading
  - 1300: irregular shards tilting off, red specks
  - 1720: the utility half in copper, red lead house half, gold property line
  - 1950: key scratch with the silver streak
  - 2030: the magnet on the pipe
- **Rounds:** 7 rounds plus the final one, plus a coordinator fix round for the beat-12 crust break (3 renders) (about 90 stills, every one looked at). There were also two isolation experiments for the washed-out macro and a 60 % crop for the copper colour.
- **Fixed after looking:**
  - Lead rendered black (dark tread-plate texture + high metallic): switched to metal_plate_02, lighter grade, metallic 0.45.
  - The macro was white and washed out: crust emission and translucency removed, and the always-on water shell removed (it tinted everything blue). The water body now appears only when the chemistry changes. Lights were cut 3x and the crust is now ochre.
  - A waffle grid and a seam line around the flake patch: two crust shells now swap at the crack, and the patch is aligned to the shell grid.
  - Coordinator fix: the beat-12 break looked like a chocolate-bar tile grid. It now uses Voronoi shards, a jagged spreading crack and a slow staggered fall. Rim shards sit flush, so no rectangular outline remains.
  - The kitchen hook was blown out: ceiling added, the window light cut from 220 W to 9 W, the interior HDRI set to 0.1 in the hook, and the camera starts closer to the glass and pushes in for 1 s before dropping.
  - The key looked like a dark outline (mirror brass in a dark room): rougher saturated brass, a real torus bow, bigger and centred on beat 3, and turned side-on to the camera on beat 17.
  - The magnet read as a blob end-on: bigger, and it now touches the pipe's right side so its U faces the camera.
  - The main was only a dot (seen end-on): it pokes out 4 m and is filmed side-on, in darker iron.
  - Wide shots were half black pit: the soil block now goes down to -30 m, the camera targets were raised, and 3/4 views were used for the long line.
  - Pebbles read as popcorn: darker and sparser.
  - Glows read white: gold, copper and red strengths lowered. Copper albedo darkened so it reads orange.
  - Red valve wheels competed with "lead = red": now dark iron.
  - The ribbed pipe elbow: the visible pipe is now a smooth curve, and the segment mesh is a hidden collider.
  - A wrong cue: "you" (beat 15) is `you2`. The first "you" is in "a quick test you can do". This made the house half glow during beats 4-8, which is fixed.

## Render time
- Cloud CPU (4 cores): 2-4 s/frame at 25 %/8 spp, and 14.6 s at 60 %/12 spp (frame 1720).
- Full 1080x1920 at 24 spp on this CPU is about 60-90 s/frame, about 37-55 h (not viable).
- On the laptop GPU (OptiX), expect about 4-10 s/frame, about 2.5-6 h. Persistent data is on.
- The heaviest frames are Set B (thousands of particles plus scatter instances) and the street wides (tuft/tree scatter).

## Still weak (laptop: check at 50-100 % before the full render)
1. **Macro look (Set B)**: the crust reads as ochre plaster with white-cyan dots. There is no water surface until "chemistry".
   - Check that beat 2 "thin crust glows cyan" reads at 100 %. If not, raise the deposit emission (B_DEPO, 0.6-1.6).
   - Before the crack, the shard gaps show as faint dark hairlines (about 42.0-42.3 s).
2. **Rigid shards** sink at about 1.3 m/s (damping 0.999), are released over about 1 s, and cross the beat-13 cut at 43.4 s. Check 42.9-45 s. Shards can pass through the static rim shards (not colliders).
3. **Magnet fall** (67.7-68.3 s): it lands near the pipe elbow and may clip the elbow (the collider is the segment mesh). Check frames 2030-2060.
4. **Key scratch**: the key tip follows the streak, but the key never visibly "presses". The scratch is a white emissive strip, which might look like a light, not metal, at 100 %. If so, lower B_SILVER emission (1.6).
5. **Thin lines in wide shots**: the 5 cm line and 6 cm copper are 2-4 px at full res in beats 6, 14, 15, 19 and 20. Copper vs lead colour was only verified on a 60 % crop.
6. **Wide shots**: the lower ~40 % of the frame is the soil cut face (vertical frame of a long horizontal section). The dusk end (73 s) has a flat grey sky and a small house.
7. **The main pokes 4 m out of the cut face**, which is a stylised diorama read. Check it does not look like a floating log at 100 %.
8. **X-ray transit** (0.9-1.6 s): the camera passes through the teal x-ray cabinet face for a few frames.
9. **Low-poly trees/bushes** (blob canopies), and the neighbours are plain boxes with windows.
10. **Captions**: 50 of 96 caption groups are dropped as title/label duplicates (long titles plus the "lead" keyword). Check the filmstrip for gaps where only the VO carries the words.

## Typography (timeline.js)
- **Labels:** 8 tracked (WATER MAIN, CURB SHUTOFF, PROTECTIVE SCALE, UTILITY, YOU, METER, SHUTOFF VALVE, SCRATCH IT). 0 are skipped and 0 sit outside x 60-950 / y 200-1500.
- **Text:** 0 titles or counters outside the safe box. The only counter is 1986 (spoken). "FLINT, 2014" is a backed text card.
- **Captions:** 46 shown, 50 dropped as duplicates.
- **NEXT tease:** "NEXT: THE CRACK THAT COMES EVERY WINTER" is 2 lines ("NEXT: THE CRACK THAT COMES EVERY" / "WINTER") in an 880x110 box over the last 2 s, then the fade.
- **Name check:** every `C.`/`EV.`/`B()`/anchor name used in timeline.js exists in timeline.json (checked with node: 34 C, 20 EV, 18 B, 8 anchors, none missing).
- **SFX:** new foley comes from `node synth_sfx.js` (16 files in sfx/). ui-* (pop, tick, ping, whoosh, impact, riser) come from the laptop UI kit.
- **Retime:** if the laptop re-runs `retime-whisper.py`, re-run build_scene.py (cues + anchors) and timeline.js before the render.
