# render-notes: door-lock-strike-plate-3d (3d-141)
- 30 fps, 1080x1920. VO 73.67 s (pauses capped, then atempo 1.03), video about 75 s. Five sets 60 units apart, each at its own scale: A 1 unit = 1 m, B 1 cm, C and D 10 cm, F 2.5 cm.
- Pin heights are computed from the key outline each frame (`profile()` + `kh()`), so pins ride the key as it slides in. The key is built from vertical strips: an n-gon with triangulate filled the cuts in.
- Booleans are applied at build time (`carve()`), nothing is recomputed per frame.
- The kick in set C is slowed down (tag on screen). The torn piece is a zigzag cut of the same board.
- Safety: no picking or bumping is shown or explained; the video ends on the fix.
- Text layer, sound and cut rule: same as house-creaks-night-3d.
