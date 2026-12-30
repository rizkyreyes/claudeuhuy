# render-notes: printed-house-walls-3d (3d-146)
- 30 fps, 1080x1920. VO 74.26 s (pauses capped), video ~75.6 s, 2,268 frames.
- `checks/make.py` builds `build_scene.py` from the load-bearing wall helpers and mid1/mid2/cam.
- `beads(name, paths, l0, l1, h, w, mat, off, prog, opening)` makes every printed line as real geometry. The point attribute `ord` holds layer + share of that layer; `prog(t)` deletes everything above it, so the wall grows line by line. `at(paths, p)` gives the nozzle position for the same number.
- `printed(name, rep, prog)`: every layer gets its own shade; the newest one is dark and wet.
- Sets W, L and R use a dark studio sky (window list in the world shader), the other sets a dusk sky.
- Real sizes: line 3/4 in x 2 1/2 in, wall about 12 in, one line outside and two inside, ties 18 in apart, 14 m (46 ft) between the rails.
- 100 homes are checked with an assert.
