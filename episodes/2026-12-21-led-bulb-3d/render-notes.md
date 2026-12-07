# render-notes: led-bulb-3d
- Scanned textures (polyhaven.txt): wood_table_001 (studio table), white_plaster_02 (ceiling), painted_plaster_wall (hallway walls), wood_floor (hallway floor). metal_plate_02 was tried for the aluminium body and dropped: every Poly Haven metal is rusty/painted (it read brown); ambientCG is blocked in the cloud. The body, LED board and fins use a procedural brushed aluminium (noise-driven roughness, anisotropic 0.5). On the laptop, swap in a clean scanned aluminium if one is available (upgrade.json "materials": Aluminium / AluHeat / FinHeat).
- Dispersion: not used (no hero clear glass up close except the dome fixture bowl, which is frosted).
- Dome fixture glass has visible_shadow off (caustics are off; otherwise it blocks the bulb's light from the room).
- Cloud CPU check stills: 8 at 25 %, 8 samples, 2-5 s each.
