// Procedural foley for garage-door-roof-3d (48 kHz mono, deterministic). Run: node synth_sfx.js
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
// wood-pop: dry crack + hollow wall body
const woodPop = (name, f, big, seed) => { const a = len(0.9), n = svf(noise(SR * 0.02, seed), 2600, 0.4); add(a, n, 0.9); add(a, svf(noise(SR * 0.05, seed + 3), 900, 0.3), 0.7, 0.004); modal(a, 0.002, f, WOOD, 0.9, 20); modal(a, 0.004, f * 0.42, WOOD, big, 11); thump(a, 0, f * 0.24, big, 10); add(a, svf(noise(a.length, seed + 7), 300, 0.4), 0.0); write(name, fades(a, 0, 250), -3); };
// storm wind: two moving noise bands, seamless enough for the crossfaded loop
{ const a = len(9), n = noise(a.length, 401); const lo = svf(n, t => 260 + 120 * Math.sin(t * 1.4) + 60 * Math.sin(t * 3.7), 0.5), hi = svf(n, t => 760 + 340 * Math.sin(t * 0.9 + 1) + 120 * Math.sin(t * 2.9), 0.16); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] * (0.8 + 0.2 * Math.sin(t * 2.1)) + 0.35 * hi[i] * (0.6 + 0.4 * Math.sin(t * 1.3 + 2)); } write("wind.wav", a, -9); }
// rain on asphalt and roof
{ const a = len(6), n = svf(noise(a.length, 411), 5200, 0.9); add(a, n, 0.35); grains(a, 900, 0, 5.9, 3800, 0.5, 421, 0.006); write("rain.wav", a, -12); }
// thunder: crack, then a rolling tail
{ const a = len(2.6); add(a, svf(noise(SR * 0.18, 431), 1500, 0.5), 0.7); const r = svf(noise(a.length, 441), t => 130 - 26 * t, 0.5, "low"); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += r[i] * 1.6 * Math.exp(-t * 1.5) * (0.7 + 0.3 * Math.sin(t * 17)); } thump(a, 0.02, 46, 1.0, 3); write("thunder.wav", fades(a, 2, 600), -3); }
// garage door bursting in: sheet metal boom with rattling panels
{ const a = len(1.6), r = rng(451); thump(a, 0, 62, 1.4, 7); for (const [t, f] of [[0, 96], [0.03, 143], [0.09, 118], [0.21, 171], [0.38, 128], [0.52, 160]]) modal(a, t, f, METAL, 0.8 * Math.exp(-t * 2), 9); grains(a, 90, 0, 0.7, 2600, 0.5, 461, 0.012, t => Math.exp(-t * 4)); write("doorbang.wav", fades(a, 0, 400), -2); }
// panels bending: slow metal groan
{ const a = len(2.0); let ph = 0; const imp = new Float32Array(a.length), r = rng(471); for (let i = 0; i < a.length; i++) { const t = i / SR; ph += (38 + 26 * t + 8 * Math.sin(t * 7)) / SR; if (ph >= 1) { ph -= 1; imp[i] = 0.6 + 0.4 * Math.abs(r()); } } const b1 = svf(imp, 420, 0.05), b2 = svf(imp, 1130, 0.05), b3 = svf(imp, 2300, 0.08); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (b1[i] + 0.6 * b2[i] + 0.25 * b3[i]) * Math.min(1, t * 1.4) ** 1.2; } write("bend.wav", fades(a, 80, 160), -8); }
// one roller popping out of the track
{ const a = len(0.4); modal(a, 0, 610, METAL, 0.9, 26); modal(a, 0.015, 240, METAL, 0.7, 20); add(a, svf(noise(SR * 0.012, 481), 3400, 0.4), 0.8); write("pop.wav", fades(a, 0, 120), -4); }
// nails pulled out of wood: rising squeal
{ const a = len(1.1); let ph = 0, imp = new Float32Array(a.length); const r = rng(491); for (let i = 0; i < a.length; i++) { const t = i / SR; ph += (140 + 190 * t + 24 * Math.sin(t * 31)) / SR; if (ph >= 1) { ph -= 1; imp[i] = 0.5 + 0.5 * Math.abs(r()); } } const b1 = svf(imp, t => 1250 + 700 * t, 0.06), b2 = svf(imp, 540, 0.12); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (b1[i] + 0.5 * b2[i]) * Math.sin(Math.PI * Math.min(1, t / 1.1)) ** 0.6; } write("nail.wav", fades(a, 30, 120), -9); }
// roof tearing off: wood ripping under a wind surge
{ const a = len(2.4), r = rng(501); add(a, svf(noise(a.length, 511), t => 300 + 520 * Math.sin(Math.PI * Math.min(1, t / 2.2)), 0.4), 0.9); env(a, t => Math.min(1, t * 5) * Math.exp(-t * 0.8)); for (let k = 0; k < 26; k++) modal(a, 0.02 + 0.9 * Math.abs(r()), 150 + 420 * Math.abs(r()), WOOD, 0.42, 22); grains(a, 220, 0, 1.3, 2100, 0.5, 521, 0.014, t => Math.exp(-t * 2)); thump(a, 0, 50, 1.1, 5); write("roof.wav", fades(a, 0, 700), -2); }
// strap landing + nails going in
{ const a = len(0.6); modal(a, 0, 760, METAL, 0.7, 15); modal(a, 0.01, 190, WOOD, 0.8, 18); thump(a, 0, 90, 0.7, 16); write("strap.wav", fades(a, 0, 200), -4); }
