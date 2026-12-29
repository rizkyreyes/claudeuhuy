// Procedural foley for door-lock-strike-plate-3d (48 kHz mono, deterministic). Run: node synth_sfx.js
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
woodPop("crack-1.wav", 300, 1.0, 101); woodPop("crack-2.wav", 420, 0.7, 111); woodPop("knock.wav", 180, 1.2, 121);
// door kick: body thump + wood panel + frame rattle
{ const a = len(1.4); thump(a, 0, 58, 1.2, 9); modal(a, 0.002, 132, WOOD, 0.9, 13); add(a, svf(noise(SR * 0.03, 201), 1700, 0.35), 0.9); for (let k = 0; k < 7; k++) modal(a, 0.09 + k * 0.045, 240 + 35 * (k % 3), WOOD, 0.22 * Math.exp(-k * 0.35), 34); write("kick.wav", fades(a, 0, 300), -2); }
// wood rip: dense cracks, splinter grains
{ const a = len(1.5); grains(a, 150, 0, 0.75, 2300, 0.9, 211, 0.012, t => Math.exp(-t * 2.6)); grains(a, 70, 0, 0.9, 900, 1.1, 221, 0.03, t => Math.exp(-t * 2.2)); for (const [t, f] of [[0, 260], [0.07, 390], [0.16, 210], [0.31, 330]]) modal(a, t, f, WOOD, 0.8, 17); thump(a, 0, 70, 0.8, 8); write("rip.wav", fades(a, 0, 400), -3); }
// debris on the floor
{ const a = len(1.3), r = rng(231); for (let k = 0; k < 15; k++) modal(a, 0.05 + 0.95 * Math.abs(r()) ** 1.3, 500 + 700 * Math.abs(r()), WOOD, 0.4 * Math.abs(r()) + 0.1, 42); write("debris.wav", fades(a, 0, 200), -10); }
// lock metal: pin ticks, key slide, plug turn, bolt clunk, spring
{ const a = len(0.14); modal(a, 0, 2900, METAL, 0.5, 60); modal(a, 0, 1350, METAL, 0.6, 70); write("pin.wav", fades(a, 0, 40), -8); }
{ const a = len(1.0); add(a, svf(noise(SR * 0.9, 241), 4200, 0.25), 0.25); env(a, t => Math.sin(Math.PI * Math.min(1, t / 0.9)) ** 0.7); for (let k = 0; k < 9; k++) modal(a, 0.10 + k * 0.088, 2500 + 260 * (k % 4), METAL, 0.45, 75); write("key-in.wav", fades(a, 10, 80), -8); }
{ const a = len(0.9); add(a, svf(noise(SR * 0.6, 251), 1500, 0.3), 0.18); modal(a, 0.0, 900, METAL, 0.35, 30); modal(a, 0.52, 620, METAL, 0.9, 24); thump(a, 0.52, 130, 0.5, 26); write("plug-turn.wav", fades(a, 5, 120), -6); }
{ const a = len(0.7); modal(a, 0, 430, METAL, 0.8, 24); modal(a, 0.012, 760, METAL, 0.4, 30); thump(a, 0, 105, 0.9, 20); add(a, svf(noise(SR * 0.012, 261), 2600, 0.4), 0.7); write("bolt.wav", fades(a, 0, 150), -4); }
{ const a = len(0.8); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = Math.sin(2 * Math.PI * (310 + 40 * Math.sin(2 * Math.PI * 17 * t)) * t) * Math.exp(-t * 7) + 0.5 * Math.sin(2 * Math.PI * 940 * t * (1 + 0.02 * Math.sin(2 * Math.PI * 23 * t))) * Math.exp(-t * 11); } write("spring.wav", fades(a, 2, 150), -11); }
// blocked: dull metal stop
{ const a = len(0.5); modal(a, 0, 240, METAL, 0.8, 30); modal(a, 0.09, 230, METAL, 0.5, 32); thump(a, 0, 90, 0.7, 24); write("blocked.wav", fades(a, 0, 120), -6); }
// screw: turning in wood (creaky ratchet), and a dropped screw
{ const a = len(1.2), r = rng(271); let ph = 0; const imp = new Float32Array(a.length); for (let i = 0; i < a.length; i++) { ph += (58 + 20 * Math.sin(i / SR * 5)) / SR; if (ph >= 1) { ph -= 1; imp[i] = 0.7 + 0.3 * Math.abs(r()); } } const b1 = svf(imp, 1150, 0.1), b2 = svf(imp, 2600, 0.12); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (b1[i] + 0.5 * b2[i]) * (0.55 + 0.45 * Math.sin(2 * Math.PI * 3.3 * t) ** 2); } write("screw-turn.wav", fades(a, 40, 120), -11); }
{ const a = len(0.9); for (const [t, g] of [[0, 1], [0.16, 0.5], [0.27, 0.28], [0.34, 0.16]]) { modal(a, t, 3300, METAL, 0.5 * g, 26); modal(a, t, 1900, METAL, 0.5 * g, 30); } write("screw-drop.wav", fades(a, 0, 200), -7); }
