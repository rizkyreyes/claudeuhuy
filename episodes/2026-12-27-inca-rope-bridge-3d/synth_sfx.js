// Procedural foley for inca-rope-bridge-3d (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept from persian-qanat-3d: deny-thud, stone-thud, stone-clack, dirt-thump, splash, gush, crumble, wood-creak (rope creak), rope-squeak (twist).
// New: mountain-wind, river-roar, rope-snap, rope-drag, grass-snap.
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
// stone-thud: a big stone lands, 0.5 s
{ const a = len(0.5); thump(a, 0, 80, 1, 14); modal(a, 0, 520, [[1, 1, 1], [2.2, 0.5, 1.8], [3.7, 0.25, 2.6]], 0.35, 35); add(a, svf(noise(2500, 1801), 1200, 0.6), 0.3); write("stone-thud.wav", fades(a, 0, 80), -4); }
// stone-clack: two stones knocking, 0.3 s
{ const a = len(0.3); modal(a, 0, 1450, [[1, 1, 1], [2.7, 0.5, 1.8], [4.6, 0.3, 2.6]], 0.6, 60); add(a, svf(noise(1200, 1901), 3000, 0.4), 0.3); write("stone-clack.wav", fades(a, 0, 40), -6); }
// dirt-thump: earth dumped on the bank, 0.6 s
{ const a = len(0.6); thump(a, 0, 62, 0.9, 10); add(a, svf(noise(a.length, 1701), 600, 0.6, "low"), 0.7); write("dirt-thump.wav", fades(a, 0, 150), -5); }
// splash: water hitting water / basin brimming over, 0.7 s
{ const a = len(0.7); add(a, svf(noise(a.length, 3301), 2600, 0.5), 0.8); thump(a, 0, 140, 0.4, 25); blips(a, 30, 0.02, 0.5, 900, 2400, 0.35, 3302, 55);
  for (let i = 0; i < a.length; i++) a[i] *= Math.exp(-i / SR * 6); write("splash.wav", fades(a, 2, 150), -6); }
// gush: a rush of water (channel opens, flush, backflow), 1.4 s
{ const a = len(1.4), n = svf(noise(a.length, 3201), t => 500 + 1600 * Math.exp(-t * 2), 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t * 12) * Math.exp(-t * 1.6); }
  blips(a, 90, 0.05, 1.2, 600, 1800, 0.3, 3202, 50); write("gush.wav", fades(a, 5, 250), -6); }
// crumble: soil chunks breaking off the tunnel roof, 1.2 s
{ const a = len(1.2); for (let k = 0; k < 14; k++) { const t0 = 0.03 + k * 0.07 + 0.03 * Math.sin(k * 7.1); thump(a, t0, 70 + 15 * (k % 4), 0.35, 18); }
  add(a, svf(noise(a.length, 7301), 900, 0.5, "low"), 0.4); write("crumble.wav", fades(a, 0, 250), -5); }
// wood-creak: boat timbers, 0.9 s
{ const a = len(0.9); let p = 0; for (let i = 0; i < a.length; i++) { const t = i / SR; const f = 180 + 60 * Math.sin(2 * Math.PI * 1.3 * t); p += 2 * Math.PI * f / SR;
    a[i] = (Math.sin(p) + 0.5 * Math.sin(2.7 * p)) * (0.5 + 0.5 * Math.sin(2 * Math.PI * 23 * t)) * Math.sin(Math.PI * t / 0.9); }
  write("wood-creak.wav", fades(a, 30, 120), -10); }
// rope-squeak: windlass rope + wooden axle, 0.7 s
{ const a = len(0.7); let p = 0; for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (520 + 140 * Math.sin(2 * Math.PI * 6 * t)) / SR; a[i] = 0.5 * Math.sin(p) * Math.sin(Math.PI * t / 0.7); }
  add(a, svf(noise(a.length, 7401), 1500, 0.3), 0.15); write("rope-squeak.wav", fades(a, 20, 120), -12); }

// mountain-wind: high gorge wind with slow gusts, 4 s (loops)
{ const a = len(4.0), n = svf(noise(a.length, 8101), t => 520 + 260 * Math.sin(2 * Math.PI * t / 4), 0.3), h = svf(noise(a.length, 8102), 2400, 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (n[i] + 0.15 * h[i]) * (0.55 + 0.45 * Math.sin(2 * Math.PI * t / 4 + 0.7)); } write("mountain-wind.wav", fades(a, 400, 400), -14); }
// river-roar: white water far below (low roar + hiss), 4 s (loops)
{ const a = len(4), lo = svf(noise(a.length, 8201), 180, 0.5, "low"), md = svf(noise(a.length, 8202), t => 1400 + 300 * Math.sin(2 * Math.PI * t / 4), 0.4);
  for (let i = 0; i < a.length; i++) a[i] = 0.9 * lo[i] + 0.4 * md[i]; write("river-roar.wav", fades(a, 400, 400), -16); }
// rope-snap: fibres tearing then a crack, 0.8 s
{ const a = len(0.8), r = rng(8301);
  for (let k = 0; k < 40; k++) { const t0 = 0.3 * Math.pow(k / 40, 0.7), i0 = Math.round(t0 * SR); for (let i = i0; i < i0 + 300 && i < a.length; i++) a[i] += 0.25 * r() * Math.exp(-(i - i0) / 60); }
  add(a, svf(noise(Math.round(SR * 0.4), 8302), 1800, 0.5), 0.9, 0.3); thump(a, 0.3, 90, 0.6, 18);
  for (let i = Math.round(0.3 * SR); i < a.length; i++) a[i] *= Math.exp(-(i / SR - 0.3) * 5); write("rope-snap.wav", fades(a, 2, 120), -4); }
// rope-drag: a heavy grass cable pulled over stone, 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 8401), t => 600 + 300 * Math.sin(2 * Math.PI * 3 * t), 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * 5.5 * t)) * Math.sin(Math.PI * t / 1.6) ** 0.5; } write("rope-drag.wav", fades(a, 60, 200), -8); }
// grass-snap: one dry blade breaking, 0.25 s
{ const a = len(0.25); add(a, svf(noise(a.length, 8501), 4200, 0.4), 0.9); modal(a, 0, 2600, [[1, 1, 1], [2.3, 0.4, 2]], 0.3, 90);
  for (let i = 0; i < a.length; i++) a[i] *= Math.exp(-i / SR * 30); write("grass-snap.wav", fades(a, 0, 40), -6); }
