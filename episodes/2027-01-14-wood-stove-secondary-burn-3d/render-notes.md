# render-notes: wood-stove-secondary-burn-3d (3d-140)
- 1 unit = 1 m, 30 fps, 1080x1920. VO 73.04 s, video 74.29 s. One stove cut in half in a cold blue room, one outside set (snowy roof + chimney).
- Scope on screen and in the voice: "many modern wood stoves", "up to a third".
- The first render pass used round() in F(); the frames in checks/redo.json (the frame before each affected cut) are rendered again with the fix.
- Text layer: `type/` (HTML + GSAP, deterministic). `node type/build.mjs` places titles and captions on the word times, `node type/render.mjs frames type_frames 4` writes transparent PNGs, `finish.sh` lays them over render.mp4, mixes the sound and normalises to -14 LUFS.
- Sound: `synth_sfx.js` makes the foley, `mix.py` places it on the event times in timeline.json and ducks it under the voice.
- Cut rule: `F()` uses the first frame at or after t. With round() the haze and props changed one frame before the camera at some cuts (a one-frame flash).
