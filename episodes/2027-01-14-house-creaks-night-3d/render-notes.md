# render-notes: house-creaks-night-3d (3d-139)
- 1 unit = 1 m, 30 fps, 1080x1920. VO 68.81 s after pause capping, video 70.24 s. Five sets 60 m apart: A house cut (x 0), B nail (60), C duct (120), D pipe wall (180), E bedroom (240).
- The whole house hangs on the HOUSE empty and scales 0.975 to 1.03 (exaggerated; tag on screen). Gold outline = daytime size.
- Duct panel = shape key "Dome": bulged out, flips in at 33.5 s with a damped ring.
- The moon is placed per frame at a fixed spot in the picture so it never sits behind a title.
- Text layer: `type/` (HTML + GSAP, deterministic). `node type/build.mjs` places titles and captions on the word times, `node type/render.mjs frames type_frames 4` writes transparent PNGs, `finish.sh` lays them over render.mp4, mixes the sound and normalises to -14 LUFS.
- Sound: `synth_sfx.js` makes the foley, `mix.py` places it on the event times in timeline.json and ducks it under the voice.
- Cut rule: `F()` uses the first frame at or after t. With round() the haze and props changed one frame before the camera at some cuts (a one-frame flash).
