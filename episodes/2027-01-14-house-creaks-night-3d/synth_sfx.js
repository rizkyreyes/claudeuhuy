// Procedural foley for house-creaks-night-3d (48 kHz mono, deterministic). Run: node synth_sfx.js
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
woodPop("pop-1.wav", 420, 0.5, 11); woodPop("pop-2.wav", 330, 0.8, 21); woodPop("pop-3.wav", 510, 0.35, 31); woodPop("crack-loud.wav", 230, 1.3, 41);
// strain: wood under tension, rising creak
{ const a = len(3.4), r = rng(51); let ph = 0; const imp = new Float32Array(a.length); for (let i = 0; i < a.length; i++) { const t = i / SR; ph += (14 + 46 * (t / 3.4) ** 2) * (1 + 0.25 * r() * 0.2) / SR; if (ph >= 1) { ph -= 1; imp[i] = 0.6 + 0.4 * Math.abs(r()); } } const b1 = svf(imp, 620, 0.08), b2 = svf(imp, 1350, 0.1); for (let i = 0; i < a.length; i++) a[i] = (b1[i] + 0.6 * b2[i]) * (0.25 + 0.75 * i / a.length); write("strain.wav", fades(a, 200, 15), -9); }
// duct: snap-in and boom
{ const a = len(1.6); modal(a, 0, 172, [[1, 1, 1], [1.58, .7, 1.2], [2.41, .5, 1.6], [3.9, .35, 2.4], [6.3, .2, 3.4]], 0.8, 5); add(a, svf(noise(SR * 0.012, 61), 3200, 0.4), 0.6); thump(a, 0, 74, 0.8, 7); write("duct-snap.wav", fades(a, 0, 500), -4); }
{ const a = len(2.4); modal(a, 0, 88, [[1, 1, 1], [1.7, .5, 1.3], [2.6, .3, 1.8]], 0.8, 2.6); thump(a, 0, 48, 1.0, 3.2); const n = svf(noise(a.length, 71), 240, 0.4); env(add(a, n, 0.25), t => Math.exp(-t * 2.2)); write("duct-boom.wav", fades(a, 0, 700), -3); }
// tick: copper on wood; rub: slow drag
{ const a = len(0.16); modal(a, 0, 1650, METAL, 0.5, 60); modal(a, 0, 780, WOOD, 0.8, 45); write("tick.wav", fades(a, 0, 40), -7); }
{ const a = len(0.28), n = svf(noise(a.length, 81), 1500, 0.2); env(add(a, n, 1), t => Math.sin(Math.PI * t / 0.28) ** 1.4); write("rub.wav", fades(a, 10, 40), -13); }
// furnace: blower bed, click off + spin-down
{ const a = len(5), lo = svf(noise(a.length, 91), 170, 0.4, "low"), m = svf(noise(a.length, 92), 420, 0.3); for (let i = 0; i < a.length; i++) a[i] = lo[i] + 0.35 * m[i] + 0.12 * Math.sin(2 * Math.PI * 58 * i / SR); write("furnace.wav", fades(a, 250, 250), -11); }
{ const a = len(1.6); modal(a, 0, 1200, METAL, 0.5, 50); const n = svf(noise(a.length, 95), t => 420 * Math.exp(-t * 1.6) + 60, 0.3); env(add(a, n, 0.9), t => Math.exp(-t * 2.4)); write("furnace-off.wav", fades(a, 0, 400), -8); }
// fridge hum, street bed, crickets, night wind
{ const a = len(4); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = Math.sin(2 * Math.PI * 60 * t) * 0.5 + 0.35 * Math.sin(2 * Math.PI * 120 * t) + 0.12 * Math.sin(2 * Math.PI * 180 * t) * (1 + 0.2 * Math.sin(2 * Math.PI * 0.5 * t)); } write("fridge.wav", fades(a, 200, 200), -14); }
{ const a = len(5), n = svf(noise(a.length, 101), t => 300 + 160 * Math.sin(2 * Math.PI * t / 5), 0.35); write("street.wav", fades(env(a, () => 0) && add(a, n, 1), 300, 300), -13); }
{ const a = len(4), r = rng(111); for (let k = 0; k < 9; k++) { const t0 = 0.15 + k * 0.42 + 0.03 * r(); for (let q = 0; q < 4; q++) { const i0 = Math.round((t0 + q * 0.034) * SR); for (let i = i0; i < Math.min(a.length, i0 + SR * 0.024); i++) { const t = (i - i0) / SR; a[i] += Math.sin(2 * Math.PI * 4350 * t) * Math.sin(Math.PI * t / 0.024); } } } write("crickets.wav", fades(a, 50, 50), -20); }
{ const a = len(5), n = svf(noise(a.length, 121), t => 380 + 260 * Math.sin(2 * Math.PI * t / 5) ** 2, 0.22), lo = svf(noise(a.length, 122), 120, 0.5, "low"); for (let i = 0; i < a.length; i++) a[i] = 0.6 * n[i] + 0.5 * lo[i]; write("night-wind.wav", fades(a, 300, 300), -16); }
{ const a = len(5), r = rng(131); blips(a, 26, 0.1, 4.7, 2600, 4600, 0.5, 132, 40); write("birds.wav", fades(a, 200, 200), -16); }
// door: swing + stick; plaster crack; switch
{ const a = len(1.0), n = svf(noise(a.length, 141), 700, 0.2); env(add(a, n, 0.25), t => t < 0.75 ? Math.sin(Math.PI * t / 0.75) : 0); thump(a, 0.78, 130, 0.9, 16); modal(a, 0.78, 300, WOOD, 0.6, 18); write("door-stop.wav", fades(a, 10, 150), -5); }
{ const a = len(1.3), r = rng(151); for (let k = 0; k < 26; k++) { const t0 = 1.1 * (k / 26) + 0.02 * r(); add(a, svf(noise(SR * 0.012, 152 + k), 1900 + 900 * r(), 0.35), 0.3 + 0.5 * Math.abs(r()), Math.max(0, t0)); } write("plaster-crack.wav", fades(a, 0, 100), -6); }
{ const a = len(0.12); modal(a, 0, 1900, METAL, 0.4, 70); modal(a, 0.03, 900, WOOD, 0.7, 60); write("switch.wav", fades(a, 0, 30), -8); }
