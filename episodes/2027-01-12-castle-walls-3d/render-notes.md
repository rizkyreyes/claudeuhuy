# render-notes: castle-walls-3d (3d-127)

## Scene
- 1 unit = 1 m, 30 fps, 1080x1920, 2307 frames (76.91 s = VO 75.41 s + 0.30 s offset + 1.2 s tail). Run from the episode folder: `blender -b -y -P build_scene.py -- --save scene.blend [--stills ...] [--anim --out frames]`. The scene builds in about 15 s, and the rigid bake takes about 20 s (CPU).
- Four sets, far apart (no shot can see another set): **A** castle at the origin, **H** hook copy of the great tower (0, 0, -6000), **B** Rochester-type great tower with the mine section (1000, 0, -3000), **C** studio compare (0, 0, -9000).
- All 18 PLAN beats are built. Beats: hook slump, drone orbit + 4 cyan outline flashes, "?" morph on the SW tower, the west wall face, the west wall split (its south half sinks away to show the ashlar skins + rubble/lime core, with a gold thickness arrow on "ten"), wall-walk + crenel arrows, top-down flanking fire lines + red ghost ladder + red foot zone turning cyan, the grooved portcullis dropping, the gate-passage section (glowing murder holes, rock/water/sand particles), the moat with a wheeled ram + siege tower stopping at the edge, the ground patch dropping away to a soil + water section, the mine tunnel advancing, 20 timber props, 22 pig-fat lumps, fire, cave-in, rigid corner collapse, square vs round compare, top-down blind wedge + dig arrow vs full ray cover, round turret rebuilt course by course, golden pull-out with the round NE tower glowing.
- There are no people anywhere, and no flags, coats of arms or numerals in 3D (the only 3D glyph is "?").
- The camera rotation is baked (no Track-To constraint), so label anchors are projected analytically. They match Blender's `world_to_camera_view` exactly (checked in the log: `PROJ check`).

## fx power-ups used (and why)
- **hdri**: two Poly Haven skies mixed per set. `kloofendal_48d_partly_cloudy_puresky` lights the castle (day). `belfast_sunset_puresky` is used at strength 0.32 for the dusk great tower and the hook, plus a warm low SUN lamp (the sunset HDRI's own sun is on the horizon and weak). The golden end uses a 0.88 sunset mix plus a gold sun, and the studio uses the day sky at 0.25 plus area lights. The HDRI rotation is keyed per set so the sky's sun (measured from the files: kloofendal az -34.3°/elev 48°, belfast az -37.7°/elev 2°) comes from where each shot needs it. Shadows in the stills agree with the lamp.
- **glare**: bloom on the fire, embers, cyan outlines/fire lines/rays, gold glows and murder-hole rims.
- **particles**:
  - dust on both collapses (low + high emitters);
  - embers/sparks from both fires;
  - murder-hole drops (rocks with floor collision, scalding water, hot sand);
  - digging debris following the tunnel face.
  - A soil-drop dust cloud was removed because it filled the frame.
- **rigid + bake**: 188 box chunks (94 per tower) for the hook corner (released on "down") and the beat-14 corner (released on "caved" + 0.08 s), in one baked cache (frames 83-1878, about 20 s). The chunks stay kinematic until release, with an outward lean about the turret's outer toe plus a horizontal expansion field in the last 5 frames, so they topple outward and break up. Each corner's ground lid (passive, animated) drops 2.4 m into the mine chamber under it. The cache lives in the .blend/memory; no cache dir is written (`*.blend` is git-ignored).
- **scatter** (Geometry Nodes): trees on the far terrain, grass tufts + field stones on the near terrain (including the drop patch), and rubble stones on the core cut face.
- **Cycles**: final 24 samples, adaptive 0.03, OptiX denoise, motion blur off, AgX Medium High Contrast.
- **Mantaflow: none** (PLAN): the moat is a water plane with an animated 4D-noise ripple bump, no shot needs a fluid sim.
- **Dispersion: not used** (no glass/ice hero).
- **Extensions**: none load in the cloud (BoltFactory, Sun Position, Camera Shakify, A.N.T., Archimesh, Bagapie: "No module named bl_ext...", extensions.blender.org blocked). The scene does not depend on them.
  - The terrain is a custom heightfield, not A.N.T., because the square moat needs an exact carved profile and the drop patch must tile seamlessly.
  - `upgrade.json` carries only the two Shakify windows (hook slump 2.8-4.3 s at 0.45, collapse burst 60.2-61.5 s at 0.6). They apply on the laptop, where Shakify is installed.
  - There is no `sun` key in upgrade.json, because it would override the per-set sun.

## Textures (polyhaven.txt, fetched in the cloud with ph-fetch; all OK)
| Texture | Used for |
|---|---|
| castle_wall_slates | curtain wall, towers, gatehouse, round tower |
| castle_wall_varriation | great tower + rebuilt corner + compare towers |
| medieval_blocks_02 | rubble/lime core face |
| leafy_grass | grass, graded greener |
| forest_ground_04 | moat banks/mud, tunnel floor, soil-section base under procedural chalk/clay/topsoil bands |
| excavated_soil_wall | pit walls |
| rough_wood | props, ram log, wheels, portcullis oak |
| weathered_planks | bridge, siege tower, ram shed, inner gate |

- The two HDRIs are kloofendal_48d_partly_cloudy_puresky and belfast_sunset_puresky.
- ambientCG (`acg_*`) is blocked in the cloud (403), so no acg ids are used.

## Check stills (cloud CPU, Cycles 25 %, 8 samples; checks/ keeps the final 8)
- **Final 8:**
  - 160 hook slump
  - 295 orbit + outlines
  - 601 wall section
  - 916 top-down fire lines
  - 1240 murder holes
  - 1760 fire in the mine
  - 1845 corner collapse
  - 2161 rebuilt round
- **Rounds:** 6 rounds plus the final one (about 80 stills in all, looked at every one).
- **Fixed after looking:**
  - Grass read as beige sand: graded greener, and the mud mask is limited to the moat ring.
  - The dusk sets looked like overcast day: the sunset HDRI was lowered and a warm low sun added.
  - The soil section looked like orange wood planks: switched to forest_ground + earthy bands.
  - White rubble stones: made darker.
  - A 60 m stray rod over the castle: a bmesh index bug in the round-tower merlons, fixed.
  - The gate towers rendered empty (EXACT boolean failure): the groove is now built as a gap, with no boolean.
  - The pit lid/cave roof rotated about the keep centre and launched the chunks: they now pivot on their own centres.
  - The lean pivot inside the corner drove the outer chunks into the ground before release: it now pivots on the outer toe.
  - Random jitter overlapped the blocks and made them explode: replaced by an expansion field.
  - A wall slab blocked the section camera: the whole south half of the west wall now sinks away.
  - The top-down shot rolled diagonally: explicit up-vector look-at.
  - Crenel arrows were invisible (end-on): side-on camera, slower and bigger arrows.
  - Murder-hole drops were too small, and the passage floor showed grass: bigger drops, raised floor.
  - The moat was hidden behind the bank: camera raised.
  - The tunnel was invisible from ground level: camera in the trench.
  - The trench floor was overlit: fill light moved.
  - The end shot was too far: shorter pull-out.
  - The keep texture looked like small bricks: scale 0.2/m.

## Render time
- Cloud CPU (4 cores): 1.9-3.1 s/frame at 25 %/8 spp; 16.5 s (orbit 295) and 20.9 s (gate section 1240) at 50 %/24 spp.
- Full 1080x1920 at 24 spp on this CPU is about 65-85 s/frame, so 2307 frames would take about 45-55 h (not viable).
- On the laptop GPU (OptiX), expect roughly 5-12 s/frame, about 3.5-8 h. Persistent data is on, so the static set geometry is reused between frames.

## Still weak (laptop: check at 50-100 % before the full render)
1. **Great tower stone** (castle_wall_varriation at 0.2/m) still reads a bit brick-orange at dusk. If it looks fake at 100 %, try `castle_wall_slates` or raise dirt.
2. **Collapse look.** The blocks are 2.5-3 m, so the corner topples as tall slabs that then break, not fine rubble. Beat 14 cuts at 61.9 s while the corner is mid-fall (intended).
   - Hook 4-6.9 s: the camera ends close to the debris, and one block can fly high.
   - If it reads too "toy", add smaller chunks or a dust burst on impact.
3. **Dust puffs** (5 % alpha spheres) may read as bubbles at full res. Lower the count or swap them for a volume if so.
4. **Murder holes**: the glow cylinders inside the holes read a bit like lamps, and the rock/water/sand streams are thin at 25 %. Check frames 1180-1270.
5. **Soil section** (48-49.7 s): the layers are subtle and the dropped area shows a large plain pit floor.
6. **Low-poly trees** (blob canopies) are only far away, but they are visible in the orbit and the end.
7. **Ram shed** reads small next to the siege tower.
8. **Rebuilt turret**: courses show gaps while stacking (71.1-72.0 s). This is intended, but check it reads as "stones stacking".
9. **Water** is an opaque dark mirror (no transmission, on purpose: no black refraction). Check that it is not too teal in the orbit.
10. **Captions**: 38 of 93 caption groups are dropped as title/label duplicates, so check the filmstrip for gaps where only the VO carries the words.

## Typography (timeline.js)
- Labels: 11 tracked labels, 0 skipped, 0 outside x 60-950 / y 200-1500.
- Text: titles and counters (1215, 40 PIGS, 10+ FT) all sit inside the safe box.
- Captions: 55 shown, 38 dropped as title duplicates. NEXT tease: "NEXT: IS YOUR WATER PIPE LEAD?" over the last 2 s, then the fade.
- Name check: every `C.`/`EV.`/`B()`/anchor name used in timeline.js exists in timeline.json (checked with node: 36 C, 25 EV, 17 B, 11 anchors, none missing).
- Retime: if the laptop re-runs `retime-whisper.py`, re-run build_scene.py (cues + anchors) and timeline.js before the render.
