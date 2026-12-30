# render-notes: fridge-cold-path-3d (3d-151)
- 30 fps, 1080x1920. `python ../../pipeline3d/kit/make.py` builds `build_scene.py` from the kit and checks/mid1, mid2, cam.
- Doors hang on `E_D` and `E_Z` at the hinge (local x -7.6..0, inside faces +y); `dang()` and `fang()` are their angles.
- `WC` = cut views (left wall hidden, foam edges shown), `WF` = front views with kitchen.
- `mist()` and `loftz()` are new in pipeline3d/kit/lib2.py.
- "The door gets the cold air last" is the script writer's conclusion from the vent position, not a quote. Keep "a lot of fridges": some have two evaporators.
