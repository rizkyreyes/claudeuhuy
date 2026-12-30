# render-notes: underwater-concrete-3d (3d-144)
- 30 fps, 1080x1920. VO 73.83 s (sentences cut out of the take with cut_vo.py, pauses capped, atempo 1.04), video ~75.2 s.
- The mound is one sheet plus a front face with nine shape keys (`cbody(u)`), `uf(t)` is the pour, `pz(t)` the pipe mouth, `lv(t)` the concrete in the pipe, `wl(t)` the water in the box.
- Water is a tinted sheet in front of the cut plus thin haze. Anything closer to the camera than the sheet loses its tint: the ball first poked through it as a bright disc, so the sheet in set E sits at y -1.7.
- Pipe concrete uses world coordinates, otherwise scaling the core stretches the stones.
- Stones fall with `fallers()`: start, end, delay per point; the stones stay where they land.
- The bucket bail hangs still, only the bucket turns.
- Type layer: a soft dark gradient (`SC` in build.mjs) sits behind titles in shots where the pale pipe crosses the top of the frame.
