# render-notes: striped-toothpaste-3d (3d-153)
- 30 fps, 1080x1920. `python ../../pipeline3d/kit/make.py` builds `build_scene.py` from the kit and checks/mid1, mid2, cam.
- `prof(z, flat)` = half axes of the tube (round shoulder, flat crimp, same length around). `sector()` = one colour slice, `CM` = slice colours.
- `squash()` + shape keys bend tube and slices together, so the borders stay in contact. `rf()` = shape key from round to crimped.
- `YC` = where the long cut runs (y = -0.5), chosen so all three colours show.
