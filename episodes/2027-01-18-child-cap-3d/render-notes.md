# render-notes: child-cap-3d (3d-148)
- 30 fps, 1080x1920, 2,060 frames, 68.7 s.
- `checks/make.py` builds `build_scene.py` from the load-bearing wall helpers and mid1/mid2/cam.
- Teeth: 12 pitches, one straight side and one ramp. `contact()` measures how high the shell must ride for the current angle, so the cap really climbs the ramp and drops at each click (`CLK`, also in timeline.json as `clicks`).
- Spring tabs scale with the gap between the caps, so they bend when the shell is pushed.
- Real caps differ by brand; the shape follows US5280842.
