# render-notes: load-bearing-wall-3d (3d-142)
- 30 fps, 1080x1920. VO 72.77 s (pauses capped, then atempo 1.03), video 74.19 s.
- The upstairs floor is two rigid halves hinged at the outer walls (`on_half()`), plus a small droop shape key (`bendy()`). `sag(t)` drives both, so furniture and people ride along.
- The people pawns are not on the floor from "take out the other one" until the kitchen part: nobody is in the collapse.
- Sagging is exaggerated and tagged on screen.
- Rings and dust stop at the next cut (`next_cut()`), otherwise they show up in the following shot.
- House lights dim while the load path glows (`dim()`), which also keeps the titles on a dark area.
- Text layer, sound and cut rule: same as house-creaks-night-3d.
