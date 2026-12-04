// Procedural roof-layers foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, studio-hum, rain-patter. New: yard-air, wood-thud, sheet-unroll, nail-gun, shingle-slap, metal-tink, water-drip, sticky-press, wind-gust.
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
// rain-patter: light rain on a roof and wires, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7151), 3500, 0.7); for (let i = 0; i < a.length; i++) a[i] = 0.35 * n[i];
  blips(a, 70, 0, 2.9, 1800, 3200, 0.25, 7152, 60); write("rain-patter.wav", fades(a, 300, 300), -16); }
// yard-air: soft outdoor air under light rain, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 6101), t => 900 + 300 * Math.sin(2 * Math.PI * t * 0.25), 0.5), l = svf(noise(a.length, 6102), 180, 0.7, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.4 * n[i] + 0.8 * l[i]; write("yard-air.wav", fades(a, 400, 400), -27); }
// wood-thud: a deck sheet landing on rafters, 0.6 s
{ const a = len(0.6); thump(a, 0, 95, 0.9, 12); modal(a, 0.0, 240, [[1, 1, 1], [2.3, 0.4, 1.5], [3.9, 0.2, 2.2]], 0.3, 16); add(a, svf(noise(SR * 0.02, 6111), 900, 0.5), 0.5); write("wood-thud.wav", fades(a, 0, 100), -3); }
// sheet-unroll: a roll of membrane unrolling (paper rustle sweep), 1.2 s
{ const a = len(1.2), n = svf(noise(a.length, 6121), t => 1500 + 1200 * t, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * t * 17)) * Math.sin(Math.PI * t / 1.2); } write("sheet-unroll.wav", fades(a, 20, 150), -9); }
// nail-gun: pneumatic nailer shot (air puff + sharp hit), 0.3 s
{ const a = len(0.3), n = svf(noise(a.length, 6131), 4500, 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.5 * n[i] * Math.exp(-t * 30); }
  thump(a, 0.004, 160, 0.7, 45); modal(a, 0.004, 1800, METAL, 0.2, 50); write("nail-gun.wav", fades(a, 0, 50), -4); }
// shingle-slap: a shingle laid down flat, 0.35 s
{ const a = len(0.35); add(a, svf(noise(SR * 0.03, 6141), 1200, 0.5), 0.9); thump(a, 0, 130, 0.4, 30); write("shingle-slap.wav", fades(a, 0, 80), -5); }
// metal-tink: a bent flashing piece set in place, 0.5 s
{ const a = len(0.5); modal(a, 0, 1450, METAL, 0.5, 14); add(a, svf(noise(SR * 0.004, 6151), 5000, 0.3), 0.4); write("metal-tink.wav", fades(a, 0, 80), -6); }
// water-drip: one drop landing on wood, 0.3 s
{ const a = len(0.3); blips(a, 1, 0.0, 0.01, 1100, 1250, 0.6, 6161, 32); thump(a, 0.0, 300, 0.15, 60); write("water-drip.wav", fades(a, 0, 60), -6); }
// sticky-press: sealant pressed (soft tacky squish), 0.7 s
{ const a = len(0.7), n = svf(noise(a.length, 6171), 700, 0.3);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.exp(-t * 6) * Math.min(1, t / 0.02); } thump(a, 0, 110, 0.4, 18); write("sticky-press.wav", fades(a, 0, 100), -7); }
// wind-gust: a gust across the roof, 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 6181), t => 500 + 900 * Math.sin(Math.PI * t / 1.6), 0.6);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 1.6); } write("wind-gust.wav", fades(a, 50, 200), -9); }
