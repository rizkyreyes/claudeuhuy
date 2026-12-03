// Procedural radon-system foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, room-tone. New: fan-hum, fan-spinup, fan-spindown, core-drill, core-thunk, gravel-rattle, pipe-slide, air-puff, sealant-squeeze, liquid-slide, earth-rumble, glint-sparkle.
const fs = require("fs"), path = require("path");
const SR = 48000, OUT = path.join(__dirname, "sfx");
fs.mkdirSync(OUT, { recursive: true });
const rng = s => () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296) * 2 - 1;
const db = x => Math.pow(10, x / 20);
function write(name, a, peakDb) {
  let pk = 0; for (const v of a) pk = Math.max(pk, Math.abs(v));
  const g = pk ? db(peakDb) / pk : 1, b = Buffer.alloc(44 + a.length * 2);
  b.write("RIFF", 0); b.writeUInt32LE(36 + a.length * 2, 4); b.write("WAVEfmt ", 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20);
  b.writeUInt16LE(1, 22); b.writeUInt32LE(SR, 24); b.writeUInt32LE(SR * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34);
  b.write("data", 36); b.writeUInt32LE(a.length * 2, 40);
  a.forEach((v, i) => b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, v * g)) * 32767), 44 + i * 2));
  fs.writeFileSync(path.join(OUT, name), b); console.log(name, (a.length / SR).toFixed(2) + "s");
}
function svf(x, fc, q, mode = "band") {
  let lo = 0, bd = 0; const y = new Float32Array(x.length);
  for (let i = 0; i < x.length; i++) {
    const f = 2 * Math.sin(Math.PI * Math.min(typeof fc === "function" ? fc(i / SR) : fc, SR / 6) / SR);
    const hi = x[i] - lo - q * bd; bd += f * hi; lo += f * bd; y[i] = mode === "low" ? lo : mode === "high" ? hi : bd;
  }
  return y;
}
const noise = (n, s) => { const r = rng(s), a = new Float32Array(n); for (let i = 0; i < n; i++) a[i] = r(); return a; };
const len = s => new Float32Array(Math.round(SR * s));
const fades = (a, inMs, outMs) => { const ni = SR * inMs / 1000, no = SR * outMs / 1000;
  for (let i = 0; i < ni; i++) a[i] *= i / ni; for (let i = 0; i < no; i++) a[a.length - 1 - i] *= i / no; return a; };
function modal(a, t0, f0, partials, amp, decay) {
  const i0 = Math.round(t0 * SR);
  for (let i = i0; i < a.length; i++) {
    const t = (i - i0) / SR; let v = 0;
    for (const [ratio, g, d] of partials) v += g * Math.sin(2 * Math.PI * f0 * ratio * t) * Math.exp(-t * decay * d);
    a[i] += amp * v; if (t > 6 / decay) break;
  }
}
function thump(a, t0, f0, amp, decay) {          // pitched-down sine hit (body of a heavy impact)
  const i0 = Math.round(t0 * SR);
  for (let i = i0; i < a.length; i++) { const t = (i - i0) / SR; a[i] += amp * Math.sin(2 * Math.PI * f0 * (1 + 1.5 * Math.exp(-t * 30)) * t) * Math.exp(-t * decay); }
}
const add = (a, b, g = 1, off = 0) => { const o = Math.round(off * SR); for (let i = 0; i < b.length && i + o < a.length; i++) a[i + o] += g * b[i]; return a; };
const METAL = [[1, 1, 1], [2.76, 0.5, 1.6], [5.4, 0.3, 2.4], [8.9, 0.15, 3.2]];
// gurgle-ish bubbles: n short rising blips scattered over dur
function blips(a, n, t0, t1, f0, f1, amp, seed, decay = 28) {
  const r = rng(seed);
  for (let k = 0; k < n; k++) { const ts = t0 + (t1 - t0) * Math.abs(r()), f = f0 + (f1 - f0) * Math.abs(r()), i0 = Math.round(ts * SR);
    for (let i = i0; i < a.length && i < i0 + SR * 0.12; i++) { const t = (i - i0) / SR; a[i] += amp * Math.sin(2 * Math.PI * f * (1 + 2.2 * t) * t) * Math.exp(-t * decay); } }
}
// fan-hum: inline radon fan drone (motor whine + soft air), loops, 3 s
{ const a = len(3);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.35 * Math.sin(2 * Math.PI * 95 * t) + 0.18 * Math.sin(2 * Math.PI * 190 * t) + 0.06 * Math.sin(2 * Math.PI * 475 * t); }
  add(a, svf(noise(a.length, 5101), 700, 0.8), 0.25); write("fan-hum.wav", fades(a, 300, 300), -18); }
// fan-spinup / fan-spindown: motor pitch sliding up / down, 1.2 s
for (const [name, up] of [["fan-spinup.wav", true], ["fan-spindown.wav", false]]) {
  const a = len(1.2), air = svf(noise(a.length, up ? 5111 : 5112), t => 300 + 500 * (up ? t / 1.2 : 1 - t / 1.2), 0.8); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR, u = up ? Math.min(1, t / 1.0) : Math.max(0, 1 - t / 1.0), f = 20 + 75 * u;
    ph += 2 * Math.PI * f / SR; a[i] = (0.6 * Math.sin(ph) + 0.25 * Math.sin(2 * ph)) * (0.3 + 0.7 * u) + 0.4 * air[i] * u; }
  write(name, fades(a, 20, 200), -10); }
// core-drill: rotary hammer biting the slab (rapid hammer blows + grind), 0.9 s
{ const a = len(0.9), g = svf(noise(a.length, 5121), 1600, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = g[i] * (0.5 + 0.5 * Math.abs(Math.sin(2 * Math.PI * 38 * t))) * 0.7; }
  for (let k = 0; k < 30; k++) thump(a, k * 0.028, 90, 0.25, 60);
  write("core-drill.wav", fades(a, 10, 120), -6); }
// core-thunk: the concrete core plug landing on the slab, 0.6 s
{ const a = len(0.6); thump(a, 0, 110, 1, 22); add(a, svf(noise(SR * 0.03, 5131), 900, 0.6), 0.6); thump(a, 0.17, 140, 0.35, 30);
  write("core-thunk.wav", fades(a, 0, 120), -5); }
// gravel-rattle: pebbles tumbling onto concrete, 0.9 s
{ const a = len(0.9), r = rng(5141);
  for (let k = 0; k < 45; k++) { const t0 = 0.8 * Math.pow(Math.abs(r()), 1.3); add(a, svf(noise(SR * 0.008, 5142 + k), 1800 + 2500 * Math.abs(r()), 0.5), 0.6 * (1 - t0 * 0.8), t0); }
  write("gravel-rattle.wav", fades(a, 0, 150), -7); }
// pipe-slide: PVC pipe sliding up through the house (hollow scrape), 1.6 s
{ const a = len(1.6); add(a, svf(noise(a.length, 5151), t => 500 + 700 * t, 2.5), 0.4); modal(a, 1.45, 620, [[1, 1, 1], [2.1, 0.4, 1.8]], 0.25, 18);
  write("pipe-slide.wav", fades(a, 120, 150), -10); }
// air-puff: exhaust leaving above the roof (soft breathy burst), 1.0 s
{ const a = len(1.0), n = svf(noise(a.length, 5161), t => 1200 - 700 * t, 0.9);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * Math.min(1, t / 1.0)); }
  write("air-puff.wav", fades(a, 30, 200), -11); }
// sealant-squeeze: caulk / sealant pouring into the crack, 1.3 s
{ const a = len(1.3); add(a, svf(noise(a.length, 5171), 420, 2.0, "low"), 0.6); blips(a, 18, 0.05, 1.2, 180, 420, 0.25, 5172, 22);
  write("sealant-squeeze.wav", fades(a, 60, 200), -9); }
// liquid-slide: the manometer liquid sliding in the U-tube (small glassy glug), 0.7 s
{ const a = len(0.7); blips(a, 6, 0.0, 0.5, 500, 900, 0.5, 5181, 30); add(a, svf(noise(a.length, 5182), 900, 1.5), 0.08);
  write("liquid-slide.wav", fades(a, 10, 150), -10); }
// earth-rumble: deep soil rumble under the radon source beat, 3 s
{ const a = len(3), lo = svf(noise(a.length, 5191), 90, 0.5, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] * 3 + 0.15 * Math.sin(2 * Math.PI * 38 * t); }
  write("earth-rumble.wav", fades(a, 400, 400), -14); }
// glint-sparkle: uranium glints flaring (tiny glassy chimes), 1.0 s
{ const a = len(1.0), r = rng(5201); for (let k = 0; k < 10; k++) modal(a, 0.7 * Math.abs(r()), 2600 + 2400 * Math.abs(r()), [[1, 1, 1], [2.4, 0.3, 1.5]], 0.15, 18);
  write("glint-sparkle.wav", fades(a, 0, 200), -12); }
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// room-tone: quiet basement (low air + faint furnace hum), 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 9051), 300, 0.4, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] + 0.05 * Math.sin(2 * Math.PI * 120 * t); }
  write("room-tone.wav", fades(a, 300, 300), -20); }
