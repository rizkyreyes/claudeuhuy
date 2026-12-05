// Procedural wall-layers foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, studio-hum, yard-air, water-drip, rain-patter, crumble. New: stud-clunk, nail-thwack, panel-slap, wrap-unroll, wind-gust, frame-creak, siding-click, batt-whump, film-crinkle, room-tone, shower-hiss, water-trickle, fire-crackle, steam-hiss, crystal-tinkle.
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
// bubbles / blips: n short rising blips scattered over t0..t1
function blips(a, n, t0, t1, f0, f1, amp, seed, decay = 28) {
  const r = rng(seed);
  for (let k = 0; k < n; k++) {
    const ts = t0 + (t1 - t0) * Math.abs(r()), f = f0 + (f1 - f0) * Math.abs(r()), i0 = Math.round(ts * SR);
    for (let i = i0; i < a.length && i < i0 + SR * 0.12; i++) { const t = (i - i0) / SR; a[i] += amp * Math.sin(2 * Math.PI * f * (1 + 2.2 * t) * t) * Math.exp(-t * decay); }
  }
}
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// studio-hum: dark studio bed for the panel macro, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8111), 260, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 55 / SR; a[i] = 0.7 * n[i] + 0.08 * Math.sin(p) + 0.04 * Math.sin(3 * p); }
  write("studio-hum.wav", fades(a, 400, 400), -26); }
// yard-air: soft outdoor air under light rain, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 6101), t => 900 + 300 * Math.sin(2 * Math.PI * t * 0.25), 0.5), l = svf(noise(a.length, 6102), 180, 0.7, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.4 * n[i] + 0.8 * l[i]; write("yard-air.wav", fades(a, 400, 400), -27); }
// water-drip: one drop landing on wood, 0.3 s
{ const a = len(0.3); blips(a, 1, 0.0, 0.01, 1100, 1250, 0.6, 6161, 32); thump(a, 0.0, 300, 0.15, 60); write("water-drip.wav", fades(a, 0, 60), -6); }
// rain-patter: light rain on a roof and wires, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7151), 3500, 0.7); for (let i = 0; i < a.length; i++) a[i] = 0.35 * n[i];
  blips(a, 70, 0, 2.9, 1800, 3200, 0.25, 7152, 60); write("rain-patter.wav", fades(a, 300, 300), -16); }
// crumble: dry clay / mortar bits trickling down, 1.2 s
{ const a = len(1.2), r = rng(9301);
  for (let k = 0; k < 60; k++) { const t0 = 1.0 * Math.pow(Math.abs(r()), 1.6), f = 1500 + 2500 * Math.abs(r());
    modal(a, t0, f, [[1, 1, 1], [2.3, 0.4, 2]], 0.18 * (1 - t0), 90); }
  add(a, svf(noise(a.length, 9302), 1800, 0.6), 0.25); write("crumble.wav", fades(a, 5, 200), -8); }
// ---------- new for wall-layers ----------
// stud-clunk: a 2x4 dropped into place on the plate (hollow wood knock), 0.5 s
{ const a = len(0.5); thump(a, 0, 150, 0.8, 26); modal(a, 0, 480, [[1, 1, 1], [2.4, 0.5, 1.8], [4.1, 0.2, 2.6]], 0.45, 30); write("stud-clunk.wav", fades(a, 0, 100), -5); }
// nail-thwack: pneumatic nailer shot (air pop + steel hit + wood), 0.35 s
{ const a = len(0.35); add(a, svf(noise(SR * 0.04, 14101), 2600, 0.5), 0.6); modal(a, 0.005, 2900, METAL, 0.35, 90); thump(a, 0.006, 190, 0.5, 45); write("nail-thwack.wav", fades(a, 0, 60), -5); }
// panel-slap: a big OSB sheet pressed onto the studs (flat slap + low boom), 0.7 s
{ const a = len(0.7); thump(a, 0, 95, 0.9, 14); add(a, svf(noise(SR * 0.06, 14201), 900, 0.6), 0.5); modal(a, 0, 260, [[1, 1, 1], [2.1, 0.4, 2]], 0.25, 18); write("panel-slap.wav", fades(a, 0, 150), -4); }
// wrap-unroll: a roll of house wrap unrolling (papery rustle with a soft roll rumble), 1.2 s
{ const a = len(1.2), n = svf(noise(a.length, 14301), t => 2500 + 1500 * Math.sin(2 * Math.PI * t * 3), 0.4), l = svf(noise(a.length, 14302), 160, 0.6, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.5 * n[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * i / SR * 7)) + 0.4 * l[i]; write("wrap-unroll.wav", fades(a, 60, 250), -10); }
// wind-gust: a gust swelling and fading, 2 s
{ const a = len(2), n = svf(noise(a.length, 14401), t => 400 + 700 * Math.sin(Math.PI * t / 2), 0.35);
  for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.sin(Math.PI * (i / a.length)); write("wind-gust.wav", fades(a, 50, 100), -10); }
// frame-creak: a bare stud frame racking (wood creak + nail squeal), 0.9 s
{ const a = len(0.9); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (210 + 90 * t + 25 * Math.sin(2 * Math.PI * 9 * t)) / SR; a[i] = 0.4 * Math.sign(Math.sin(p)) * Math.exp(-1.5 * t) * (0.6 + 0.4 * Math.sin(2 * Math.PI * 23 * t)); }
  write("frame-creak.wav", fades(svf(a, 900, 0.5), 30, 200), -9); }
// siding-click: a vinyl siding course snapping into the course below, 0.25 s
{ const a = len(0.25); modal(a, 0, 1700, [[1, 1, 1], [2.3, 0.5, 1.6]], 0.6, 70); thump(a, 0, 260, 0.25, 50); write("siding-click.wav", fades(a, 0, 50), -6); }
// batt-whump: a soft fiberglass batt pushed into a bay, 0.5 s
{ const a = len(0.5); add(a, svf(noise(a.length, 14501), 600, 0.7, "low"), 0.9); thump(a, 0, 70, 0.4, 18); for (let i = 0; i < a.length; i++) a[i] *= Math.exp(-6 * i / SR); write("batt-whump.wav", fades(a, 10, 120), -8); }
// film-crinkle: thin plastic film unrolled and stretched, 1.2 s
{ const a = len(1.2), r = rng(14601); add(a, svf(noise(a.length, 14602), 5200, 0.5), 0.2);
  for (let k = 0; k < 90; k++) modal(a, 1.15 * Math.abs(r()), 3500 + 3000 * Math.abs(r()), [[1, 1, 1]], 0.06, 200); write("film-crinkle.wav", fades(a, 40, 200), -12); }
// room-tone: quiet indoor room with a far furnace, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 14701), 320, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; a[i] = 0.7 * n[i] + 0.03 * Math.sin(p); } write("room-tone.wav", fades(a, 400, 400), -28); }
// shower-hiss: a running shower behind glass, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 14801), 4200, 0.5); for (let i = 0; i < a.length; i++) a[i] = 0.6 * n[i];
  blips(a, 90, 0, 2.95, 900, 1600, 0.12, 14802, 70); write("shower-hiss.wav", fades(a, 300, 300), -20); }
// water-trickle: thin water running down a sheet, 2 s (loops)
{ const a = len(2); blips(a, 50, 0, 1.95, 700, 1500, 0.35, 14901, 40); add(a, svf(noise(a.length, 14902), 1200, 0.6), 0.1); write("water-trickle.wav", fades(a, 200, 200), -16); }
// fire-crackle: flames with pops, 3 s (loops)
{ const a = len(3), l = svf(noise(a.length, 15001), 300, 0.6, "low"), r = rng(15002);
  for (let i = 0; i < a.length; i++) a[i] = 0.7 * l[i] * (0.7 + 0.3 * Math.sin(2 * Math.PI * i / SR * 1.3));
  for (let k = 0; k < 40; k++) add(a, svf(noise(SR * 0.01, 15003 + k), 2500 + 2000 * Math.abs(r()), 0.5), 0.4 * Math.abs(r()), 2.95 * Math.abs(r()));
  write("fire-crackle.wav", fades(a, 300, 300), -12); }
// steam-hiss: steam escaping from a hot board, 2 s
{ const a = len(2), n = svf(noise(a.length, 15101), 6000, 0.4, "high"); for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.min(1, i / (SR * 0.3)); write("steam-hiss.wav", fades(a, 0, 300), -14); }
// crystal-tinkle: glassy sparkle for the water locked in the gypsum crystals, 1.2 s
{ const a = len(1.2), r = rng(15201); for (let k = 0; k < 14; k++) modal(a, 0.9 * Math.abs(r()), 2400 + 2600 * Math.abs(r()), [[1, 1, 1], [2.76, 0.3, 1.5]], 0.15, 9);
  write("crystal-tinkle.wav", fades(a, 0, 300), -10); }
