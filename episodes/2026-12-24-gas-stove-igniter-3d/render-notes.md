# render-notes: gas-stove-igniter-3d
- Scanned textures (polyhaven.txt): interior_tiles (backsplash), granite_tile (counters), wood_floor_worn (floor), painted_plaster_wall (wall), fine_grained_wood (cabinets). Range steel, enamel, cast iron, brass, ceramic and the macro sets are procedural (clean appliance finishes; no good scan for stainless/enamel).
- HDRI: bundled "interior" (light only, show_background off). Engine: Cycles (final 24 samples + OptiX).
- Dispersion: not used (no clear glass/ice up close; the drops are tiny).
- Mantaflow: not used (gas + air read better as beads).
- Rigid: grates (kinematic slide, then fall onto the counters at ~18.4 s); bake on the laptop (render.sh does it; cloud stills used --no-rigid-bake only for the last rebuild).
- Cloud CPU check stills: 8 at 25 %, 8 samples (checks/), ~1 s each.
- Laptop GPU check: the gas haze at 9-13 s (pink beads) should read as leaking gas, not bubbles (lower emission to ~2 if too candy-like); the spark bolts are 2-frame flashes, check they are visible at 24 samples (hook 0.6-2.3 s, M 25-35 s, top-down 38.8-43 s); oven floor shot (5-9 s, 48-53 s): glow bar + bake flames visible.
