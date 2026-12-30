# render-notes: parking-pawl-3d (3d-150)
- 30 fps, 1080x1920. `python ../../pipeline3d/kit/make.py` builds `build_scene.py` from the kit and checks/mid1, mid2, cam.
- `gph()` turns the gear, `paw()` lowers the arm (1 = in the notch), `load()` lights the contact line. The gear has 9 notches; angle 0 puts a notch under the arm, .036 rad brings its wall against the tooth.
- Everything on the hill hangs on `E_H`, tilted 9 degrees; `hp()` gives world positions for camera and lamps.
- The planet gears behind the park gear are set dressing: layouts differ between gearboxes.
