# render-notes: hot-water-wait-3d
- Scanned textures (polyhaven.txt): concrete_floor_worn_001 (slab + utility floor), wood_floor_worn (living room), painted_plaster_wall (walls), interior_tiles (bathroom), fine_grained_wood (vanity). Heater shell, steel, chrome, pump, porcelain, jugs and the x-ray tubes are procedural.
- HDRI: bundled "interior" (light only). Engine: Cycles (final 24 samples + OptiX). Warm "morning" area light fades in for the CTA.
- Dispersion: not used (the x-ray tubes are thin and lit from the water inside; no backlit hero glass).
- Mantaflow: not used (temperature-coloured segments + beads).
- Rigid: 48 gallon jugs, baked for ~5.2-10.6 s only (render.sh bakes; the committed timeline.json came from a --no-rigid-bake build, anchors do not depend on it).
- Cloud CPU check stills: 8 at 25 %, 8 samples (checks/), ~1 s each.
- Laptop GPU check: the wide house shots (10.5-13.8 s, 64.9-69.5 s) are small in frame by design (whole run in one picture); if they read too small, push lens 13.5 -> 15 and accept cropping the far utility wall. Water segment colours (blue / purple / red) must stay saturated through the glass tubes at 24 samples. Basin inside reads dark: add a small fill light if it looks like a hole.
