// Procedural foley for lead-service-line-3d (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// adapted from castle-walls-3d synth_sfx.js (helpers, deny-thud kept). New: yard-bed, basement-hum, water-flow, key-jingle, key-scrape,
// magnet-clink, magnet-slide, magnet-drop, crust-crack, crust-crumble, dig-crunch, sparkle-tick, stamp-thud, pipe-tick, low-rumble.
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
const noise = (n, s) => { const r = rng(s), a = new Float32Array(Math.round(n)); for (let i = 0; i < a.length; i++) a[i] = r(); return a; };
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
const env = (a, fn) => { for (let i = 0; i < a.length; i++) a[i] *= fn(i / SR); return a; };
const METAL = [[1, 1, 1], [2.76, 0.5, 1.6], [5.4, 0.3, 2.4], [8.9, 0.15, 3.2]];
const WOOD = [[1, 1, 1], [2.3, 0.45, 1.8], [3.9, 0.25, 2.6], [6.1, 0.1, 3.5]];
const STONE = [[1, 1, 1], [1.9, 0.6, 1.5], [3.3, 0.35, 2.2], [5.2, 0.2, 3.0]];
function blips(a, n, t0, t1, f0, f1, amp, seed, decay = 28) {
  const r = rng(seed);
  for (let k = 0; k < n; k++) {
    const ts = t0 + (t1 - t0) * Math.abs(r()), f = f0 + (f1 - f0) * Math.abs(r()), i0 = Math.round(ts * SR);
    for (let i = i0; i < a.length && i < i0 + SR * 0.12; i++) { const t = (i - i0) / SR; a[i] += amp * Math.sin(2 * Math.PI * f * (1 + 2.2 * t) * t) * Math.exp(-t * decay); }
  }
}
// grains: n short filtered noise ticks (gravel, crackle, debris)
function grains(a, n, t0, t1, fc, amp, seed, dur = 0.012, shape = t => 1) {
  const r = rng(seed); const g = svf(noise(SR * dur, seed + 1), fc, 0.5);
  for (let k = 0; k < n; k++) { const ts = t0 + (t1 - t0) * Math.abs(r()); add(a, g, amp * (0.4 + 0.6 * Math.abs(r())) * shape(ts), ts); }
}
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// yard-bed: suburban outdoor air (soft wind + far traffic hush + a few faint bird chirps), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 3101), t => 420 + 160 * Math.sin(2 * Math.PI * t / 4), 0.4), far = svf(noise(a.length, 3102), 180, 0.6, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.7 * n[i] + 0.5 * far[i];
  const r = rng(3103);
  for (let k = 0; k < 4; k++) { const t0 = 0.3 + 3.2 * Math.abs(r()), f0 = 3200 + 1200 * Math.abs(r()), i0 = Math.round(t0 * SR);
    for (let i = i0; i < Math.min(a.length, i0 + SR * 0.09); i++) { const t = (i - i0) / SR; a[i] += 0.05 * Math.sin(2 * Math.PI * f0 * (1 + 0.6 * t / 0.09) * t) * Math.sin(Math.PI * t / 0.09); } }
  write("yard-bed.wav", fades(a, 400, 400), -24); }
// basement-hum: low room tone + faint furnace hum, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 3201), 220, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; a[i] = 0.75 * n[i] + 0.06 * Math.sin(p) + 0.03 * Math.sin(2 * p); }
  write("basement-hum.wav", fades(a, 400, 400), -26); }
// water-flow: water rushing inside a pipe (band noise + gurgle blips), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 3301), t => 900 + 250 * Math.sin(2 * Math.PI * t / 2), 0.45), lo = svf(noise(a.length, 3302), 160, 0.5, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.6 * n[i] + 0.5 * lo[i];
  blips(a, 40, 0.1, 3.8, 300, 900, 0.05, 3303, 40); write("water-flow.wav", fades(a, 400, 400), -18); }
// key-jingle: a single key turning in the air (two small metal ticks + ring), 0.7 s
{ const a = len(0.7); modal(a, 0.0, 2900, METAL, 0.5, 30); modal(a, 0.12, 3400, METAL, 0.35, 34); modal(a, 0.27, 2600, METAL, 0.25, 40);
  write("key-jingle.wav", fades(a, 0, 120), -6); }
// key-scrape: a key tip dragged down soft lead (gritty scrape with a pitched squeal), 1.3 s
{ const a = len(1.3), n = svf(noise(a.length, 3401), t => 2400 + 700 * Math.sin(2 * Math.PI * t * 5), 0.2);
  env(add(a, n, 1), t => Math.min(1, t / 0.05) * Math.max(0, 1 - Math.max(0, t - 1.0) / 0.3));
  let p = 0; for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (1800 + 200 * Math.sin(2 * Math.PI * 7 * t)) / SR; a[i] += 0.12 * Math.sin(p) * Math.min(1, t / 0.1) * Math.max(0, 1 - t / 1.3); }
  grains(a, 120, 0.02, 1.1, 3500, 0.25, 3402, 0.004); write("key-scrape.wav", fades(a, 5, 150), -5); }
// magnet-clink: a steel-tipped magnet touching the pipe (dull, no ring: lead is soft), 0.35 s
{ const a = len(0.35); modal(a, 0, 900, METAL, 0.5, 70); thump(a, 0, 160, 0.4, 40); add(a, svf(noise(SR * 0.006, 3501), 3000, 0.5), 0.4); write("magnet-clink.wav", fades(a, 0, 60), -5); }
// magnet-slide: the magnet sliding down the pipe, 0.5 s
{ const a = len(0.5), n = svf(noise(a.length, 3601), t => 1400 - 600 * t / 0.5, 0.3); env(add(a, n, 1), t => Math.sin(Math.PI * Math.min(1, t / 0.5))); write("magnet-slide.wav", fades(a, 10, 80), -10); }
// magnet-drop: the magnet hits the concrete floor and bounces twice, 0.9 s
{ const a = len(0.9); modal(a, 0.0, 1200, METAL, 0.6, 35); thump(a, 0, 140, 0.5, 30); modal(a, 0.21, 1250, METAL, 0.3, 45); modal(a, 0.34, 1300, METAL, 0.15, 55);
  add(a, svf(noise(SR * 0.01, 3701), 2500, 0.5), 0.5); write("magnet-drop.wav", fades(a, 0, 150), -4); }
// crust-crack: brittle mineral scale cracking (sharp ticks + crunch), 0.6 s
{ const a = len(0.6); grains(a, 40, 0.0, 0.25, 4200, 0.6, 3801, 0.004, t => Math.exp(-t * 8)); add(a, svf(noise(SR * 0.04, 3802), 1800, 0.4), 0.6);
  modal(a, 0, 1600, STONE, 0.25, 60); write("crust-crack.wav", fades(a, 0, 150), -5); }
// crust-crumble: flakes breaking off and tumbling away in the water, 1.6 s
{ const a = len(1.6); grains(a, 260, 0.02, 1.4, 2600, 0.3, 3901, 0.006, t => Math.exp(-t * 1.6)); add(a, env(svf(noise(a.length, 3902), 500, 0.5), t => Math.exp(-t * 2.2)), 0.3);
  write("crust-crumble.wav", fades(a, 0, 300), -6); }
// dig-crunch: a shovel into soil and gravel, two bites, 1.2 s
{ const a = len(1.2);
  for (const t0 of [0.0, 0.55]) { thump(a, t0, 90, 0.6, 18); grains(a, 220, t0, t0 + 0.35, 1600, 0.35, 4001 + t0 * 10, 0.008, t => Math.exp(-(t - t0) * 6)); modal(a, t0, 700, METAL, 0.15, 50); }
  write("dig-crunch.wav", fades(a, 0, 200), -4); }
// sparkle-tick: a crystalline tick (scale building up), 0.25 s
{ const a = len(0.25); modal(a, 0, 4200, [[1, 1, 1], [2.1, 0.4, 1.5], [3.3, 0.2, 2.2]], 0.6, 28); write("sparkle-tick.wav", fades(a, 0, 60), -10); }
// stamp-thud: a rubber stamp hitting paper ("1986 ... banned"), 0.5 s
{ const a = len(0.5); thump(a, 0, 75, 1, 16); add(a, svf(noise(SR * 0.03, 4101), 900, 0.5), 0.5); write("stamp-thud.wav", fades(a, 0, 100), -4); }
// pipe-tick: a fingernail tick on a metal pipe (the valve), 0.2 s
{ const a = len(0.2); modal(a, 0, 1500, METAL, 0.6, 60); add(a, svf(noise(SR * 0.004, 4201), 3000, 0.5), 0.4); write("pipe-tick.wav", fades(a, 0, 40), -6); }
// low-rumble: soft low swell (x-ray push-in, chemistry change, the dig), 2.5 s
{ const a = len(2.5), n = svf(noise(a.length, 4301), 75, 0.4, "low");
  env(add(a, n, 1.0), t => Math.sin(Math.PI * Math.min(1, t / 2.5)) ** 0.7); thump(a, 0.05, 42, 0.3, 3); write("low-rumble.wav", fades(a, 60, 400), -8); }
