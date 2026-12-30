// timeline.json + word times -> type/data.js: captions one word at a time, no titles (batch 1 brief)
import fs from "fs"; const D = new URL("..", import.meta.url); const rd = f => JSON.parse(fs.readFileSync(new URL(f, D)));
const TL = rd("timeline.json"), W = rd("assets/vo/audio_meta.json").scenes[0].words, VO = TL.vo_offset;
const GOLD = new Set((rd("script.json").gold || "").split(" "));
const caps = W.map((w, i) => { const s = w.start + VO, n = W[i + 1]; return { s: +s.toFixed(3), e: +Math.min(n ? n.start + VO : TL.duration - .62, w.end + VO + .45).toFixed(3), t: w.text.replace(/[.,:;]$/, ""), g: GOLD.has(w.text.toLowerCase().replace(/[^a-z']/g, "")) ? 1 : 0 }; });
fs.writeFileSync(new URL("type/data.js", D), "window.DATA=" + JSON.stringify({ T: [], L: [], SC: [], caps, anchors: {}, dur: TL.duration, fps: TL.fps, frames: TL.frames }));
console.log("captions", caps.length, "gold", caps.filter(c => c.g).length, "shortest", Math.min(...caps.map(c => c.e - c.s)).toFixed(2), "longest word", caps.map(c => c.t).sort((a, b) => b.length - a.length)[0]);
