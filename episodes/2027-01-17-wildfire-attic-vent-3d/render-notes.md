# render-notes: wildfire-attic-vent-3d (3d-145)
- 30 fps, 1080x1920. VO 74.39 s (pauses capped, atempo 1.025), video ~75.7 s.
- `checks/make.py` builds `build_scene.py` from the load-bearing wall helpers, the house of the garage door episode (without braces and straps) and mid1/mid2/cam.
- `burning(material, distance)` chars any material from a point or along an axis with a glowing edge; used on boxes, papers and the fence. `fy(t)` is the fire front on the fence.
- Flames are cards that turn to the camera (`card()`, `FACE`), same shader as the wood stove video.
- AgX turns pure red light pink: embers need green in the colour (1.0, .33, .022) and a strength under 4.
- The ridge mesh reached set B as a black hill, so it is only visible in the street shots.
- Boards whose faces lie in the same plane show black marks: keep one of them 0.04 thicker.
- Homes in the model: 487 + 1,414 + 165, checked with asserts.
