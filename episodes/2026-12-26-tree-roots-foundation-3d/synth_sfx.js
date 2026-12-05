// Procedural tree-roots-foundation foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept from downspout-drain: deny-thud, studio-hum, yard-air, water-drip, rain-patter. New: root-sip, crack-stinger, crumble, soil-crackle, clay-swell, house-creak, tree-fall, barrier-slide, summer-birds, chip-patter.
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
// ---------- new for tree-roots-foundation ----------
// root-sip: water drawn slowly through the soil into roots (soft low gurgle + tiny bubbles), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 9101), t => 420 + 120 * Math.sin(2 * Math.PI * t * 0.6), 0.3);
  for (let i = 0; i < a.length; i++) a[i] = 0.6 * n[i]; blips(a, 26, 0.1, 2.9, 500, 900, 0.18, 9102, 40); write("root-sip.wav", fades(a, 300, 300), -24); }
// crack-stinger: masonry cracking (sharp snap + gritty tear + low thump), 0.9 s
{ const a = len(0.9); add(a, svf(noise(SR * 0.05, 9201), 3800, 0.4, "high"), 1.0);
  const tear = svf(noise(SR * 0.5, 9202), t => 2600 - 2400 * t, 0.5); for (let i = 0; i < tear.length; i++) tear[i] *= Math.exp(-i / SR * 6);
  add(a, tear, 0.8, 0.03); thump(a, 0.0, 55, 0.7, 9); write("crack-stinger.wav", fades(a, 0, 120), -3); }
// crumble: dry clay / mortar bits trickling down, 1.2 s
{ const a = len(1.2), r = rng(9301);
  for (let k = 0; k < 60; k++) { const t0 = 1.0 * Math.pow(Math.abs(r()), 1.6), f = 1500 + 2500 * Math.abs(r());
    modal(a, t0, f, [[1, 1, 1], [2.3, 0.4, 2]], 0.18 * (1 - t0), 90); }
  add(a, svf(noise(a.length, 9302), 1800, 0.6), 0.25); write("crumble.wav", fades(a, 5, 200), -8); }
// soil-crackle: clay drying and splitting (dry ticks), 1.8 s
{ const a = len(1.8), r = rng(9401);
  for (let k = 0; k < 45; k++) { const t0 = 1.7 * Math.abs(r()); modal(a, t0, 900 + 1800 * Math.abs(r()), [[1, 1, 1], [3.1, 0.3, 2]], 0.25, 120); }
  write("soil-crackle.wav", fades(a, 20, 200), -10); }
// clay-swell: wet clay swelling (slow low squelch rising), 1.4 s
{ const a = len(1.4), n = svf(noise(a.length, 9501), t => 160 + 260 * t, 0.25, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (70 + 60 * t) / SR; a[i] = (0.8 * n[i] + 0.25 * Math.sin(p)) * Math.sin(Math.PI * Math.min(1, t / 1.4)); }
  blips(a, 8, 0.2, 1.2, 260, 420, 0.2, 9502, 18); write("clay-swell.wav", fades(a, 60, 200), -9); }
// house-creak: wood framing / masonry under strain, 1.2 s
{ const a = len(1.2), r = rng(9601);
  for (let i = 0; i < a.length; i++) { const t = i / SR, f = 140 + 60 * Math.sin(2 * Math.PI * 1.3 * t); const pulse = Math.max(0, Math.sin(2 * Math.PI * f * t)) ** 6;
    a[i] = pulse * (0.6 + 0.4 * r()) * Math.sin(Math.PI * Math.min(1, t / 1.2)); }
  write("house-creak.wav", fades(svf(a, 900, 0.5), 30, 200), -9); }
// tree-fall: creak + whoosh of the crown + heavy ground thump + leaf crash, 2.6 s
{ const a = len(2.6), r = rng(9701);
  for (let i = 0; i < SR * 0.9; i++) { const t = i / SR, f = 90 + 40 * t; a[i] += 0.5 * Math.max(0, Math.sin(2 * Math.PI * f * t)) ** 8 * (0.7 + 0.3 * r()); }
  const wh = svf(noise(SR * 1.2, 9702), t => 400 + 900 * t, 0.5); for (let i = 0; i < wh.length; i++) wh[i] *= Math.sin(Math.PI * i / wh.length);
  add(a, wh, 0.7, 0.4); thump(a, 1.15, 38, 1.0, 5); add(a, svf(noise(SR * 1.2, 9703), 3000, 0.6), 0.35, 1.15);
  for (let k = 0; k < 40; k++) modal(a, 1.15 + 0.6 * Math.abs(r()), 1800 + 2000 * Math.abs(r()), [[1, 1, 1]], 0.08, 60);
  write("tree-fall.wav", fades(a, 10, 400), -3); }
// barrier-slide: a plastic panel sliding into the soil, 0.7 s
{ const a = len(0.7), n = svf(noise(a.length, 9801), t => 900 - 500 * t, 0.4); for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.exp(-i / SR * 3);
  thump(a, 0.5, 80, 0.5, 20); write("barrier-slide.wav", fades(a, 20, 120), -8); }
// summer-birds: distant chirps over soft air, 4 s (loops)
{ const a = len(4), r = rng(9901), l = svf(noise(a.length, 9902), 700, 0.6);
  for (let i = 0; i < a.length; i++) a[i] = 0.25 * l[i];
  for (let k = 0; k < 9; k++) { const t0 = 0.2 + 3.4 * Math.abs(r()), f0 = 2600 + 1400 * Math.abs(r()), i0 = Math.round(t0 * SR);
    for (let i = i0; i < i0 + SR * 0.09 && i < a.length; i++) { const t = (i - i0) / SR; a[i] += 0.12 * Math.sin(2 * Math.PI * (f0 + 9000 * t) * t) * Math.sin(Math.PI * t / 0.09); } }
  write("summer-birds.wav", fades(a, 400, 400), -26); }
// chip-patter: mortar chips landing on mulch, 0.9 s
{ const a = len(0.9), r = rng(9951);
  for (let k = 0; k < 12; k++) { const t0 = 0.6 * Math.abs(r()); modal(a, t0, 700 + 900 * Math.abs(r()), [[1, 1, 1], [2.5, 0.3, 2]], 0.3, 70); thump(a, t0, 120, 0.1, 50); }
  write("chip-patter.wav", fades(a, 5, 150), -9); }
