# render-notes: microwave-hot-spots-3d
- Scanned textures (polyhaven.txt): granite_tile (counter), interior_tiles (backsplash), fine_grained_wood (cabinets), painted_plaster_wall (wall). Microwave body, cavity enamel, mica cover, glass turntable, bowl, blobs and soup tiles are procedural.
- The soup heat map is COMPUTED in build_scene.py (per frame, each of ~120 tiles integrates I = sin^2(kx) sin^2(ky), k = pi/6 cm, at its world position as the plate turns); keyframes every 6 frames. It illustrates the idea; real patterns vary per oven (publish.md says so).
- HDRI: bundled "interior" (light only). Engine: Cycles (final 24 samples + OptiX). KTop area light has visible_glossy off (it made a white hotspot in the door glass); cavity lamp moved to the back-left corner (a hotspot on the lid otherwise).
- Dispersion: not used (door glass and turntable are not backlit hero glass; would add speckle at 24 samples).
- Mantaflow: not used (no flowing liquid; computed heat map instead).
- Rigid: top, right side and door fall onto the counter at ~7.6 s; baked over ~7.5-16 s (render.sh bakes; committed timeline.json from a rigid-baked still build).
- Cloud CPU check stills: 8 at 25 %, 8 samples (checks/), ~1-3 s each.
- Laptop GPU check: the door-glass shot (4.8-7.5 s) is dark; if the bowl does not read, raise MWLamp to ~800 or exposure +0.3 for that shot. Blobs + soup colours must stay saturated (not pastel) at 24 samples with glare. CTA: door + lid come back (MWDoorBack / MWTopBack) while the fallen shells hide.
