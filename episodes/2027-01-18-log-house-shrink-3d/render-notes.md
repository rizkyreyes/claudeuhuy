# render-notes: log-house-shrink-3d (3d-147)
- 30 fps, 1080x1920, 2,128 frames. VO 69.5 s (pauses capped).
- `checks/make.py` builds `build_scene.py` from the load-bearing wall helpers and mid1/mid2/cam.
- `log()` makes one uneven peeled log, `logwall()` a wall of ten; every wall hangs on an empty whose height is scaled by 1 - .0625 (3/4 in per foot).
- Window opening is 1.23 m high, so 3/4 in per foot closes a gap of about 3 in. The drawing and the numbers agree.
- Log ends use a second material with rings and small cracks (`ENDS`).
