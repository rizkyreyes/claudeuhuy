# render-notes: gas-nozzle-hole-3d (3d-149)
- 30 fps, 1080x1920, 1,787 frames, 59.6 s. `python ../../pipeline3d/kit/make.py` builds `build_scene.py` from the kit and checks/mid1, mid2, cam.
- The lever is a real linkage: `H8()` is its height at the valve stem, from the front pivot (`trip`) and the far end (`sq`). Pivot drops, valve closes, far end stays up.
- Air and suction share the space above the disc, as in the sources; port at the throat of the narrowing.
- `lev()` is the fuel height in the filler pipe; `under()` clips the liquid shader at that height.
