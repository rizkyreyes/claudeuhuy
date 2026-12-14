// Procedural sidewalk-joint foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// reused kit from frost-heave-footing-3d (deny-thud, studio-hum, room-tone, water-drip, concrete-crack); new here: street-air, concrete-snap, concrete-saw, wet-sizzle, press-groan, chip-tick, slab-scrape.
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
const WOOD = [[1, 1, 1], [2.3, 0.45, 1.8], [3.9, 0.25, 2.6], [6.1, 0.1, 3.5]];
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
// studio-hum: dark studio bed for the macro sets, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8111), 260, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 55 / SR; a[i] = 0.7 * n[i] + 0.08 * Math.sin(p) + 0.04 * Math.sin(3 * p); }
  write("studio-hum.wav", fades(a, 400, 400), -26); }
// room-tone: quiet kitchen, 4 s (loops)
{ const a = len(4), l = svf(noise(a.length, 7201), 220, 0.7, "low"), h = svf(noise(a.length, 7202), 1800, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.9 * l[i] + 0.08 * h[i]; write("room-tone.wav", fades(a, 400, 400), -30); }
// mains-hum: quiet 60 Hz hum bed inside the module, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 9571), 300, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; a[i] = 0.4 * Math.sin(p) + 0.2 * Math.sin(2 * p) + 0.08 * Math.sin(3 * p) + 0.5 * n[i]; } write("mains-hum.wav", fades(a, 300, 300), -22); }
// water-drip: a single drop, 0.3 s
{ const a = len(0.3); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (900 + 1600 * Math.exp(-t * 40)) / SR; a[i] = Math.sin(p) * Math.exp(-t * 28); } write("water-drip.wav", fades(a, 1, 60), -10); }
// concrete-crack: a sharp crack + grit, 0.7 s
{ const a = len(0.7); add(a, svf(noise(SR * 0.006, 14051), 2400, 0.3), 1.0); modal(a, 0.001, 700, WOOD, 0.4, 25); thump(a, 0.001, 60, 0.4, 12);
  add(a, svf(noise(SR * 0.3, 14052), 3000, 0.4), 0.15, 0.02); write("concrete-crack.wav", fades(a, 0, 150), -4); }
// street-air: quiet suburban outdoor bed (distant traffic rumble + air), 4 s (loops)
{ const a = len(4), l = svf(noise(a.length, 15001), 140, 0.7, "low"), h = svf(noise(a.length, 15002), 2400, 0.6);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.9 * l[i] * (0.8 + 0.2 * Math.sin(2 * Math.PI * 0.3 * t)) + 0.05 * h[i]; } write("street-air.wav", fades(a, 400, 400), -28); }
// concrete-snap: a slab parting under a groove: low crack + body thump + grit, 0.6 s
{ const a = len(0.6); add(a, svf(noise(SR * 0.012, 15011), 1400, 0.3), 1.0); thump(a, 0.002, 60, 0.7, 14);
  add(a, svf(noise(SR * 0.25, 15012), 2600, 0.45), 0.12, 0.03); write("concrete-snap.wav", fades(a, 0, 120), -4); }
// concrete-saw: a wet-cut diamond blade in concrete, 1.4 s (loops)
{ const a = len(1.4), g = svf(noise(a.length, 15021), 3400, 0.25), r = svf(noise(a.length, 15022), 900, 0.5); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * 165 / SR;
    a[i] = 0.35 * Math.sin(p) + 0.15 * Math.sin(2 * p) + 0.12 * Math.sin(3 * p) + 0.6 * g[i] * (0.75 + 0.25 * Math.sin(2 * Math.PI * 11 * t)) + 0.3 * r[i]; }
  write("concrete-saw.wav", fades(a, 60, 120), -12); }
// wet-sizzle: water leaving the fresh slab (soft fizz), 2 s (loops)
{ const a = len(2), n = svf(noise(a.length, 15031), 6000, 0.3); blips(a, 40, 0, 1.9, 2500, 5200, 0.25, 15032, 60);
  for (let i = 0; i < a.length; i++) a[i] += 0.3 * n[i]; write("wet-sizzle.wav", fades(a, 200, 300), -20); }
// press-groan: a test press loading a cylinder (rising low groan), 1.2 s
{ const a = len(1.2); let p = 0; const n = svf(noise(a.length, 15041), 300, 0.6, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (55 + 25 * t) / SR; a[i] = (0.5 * Math.sin(p) + 0.6 * n[i]) * Math.min(1, t / 0.2); }
  write("press-groan.wav", fades(a, 0, 250), -10); }
// chip-tick: a small concrete chip landing, 0.2 s
{ const a = len(0.2); add(a, svf(noise(SR * 0.003, 15051), 3800, 0.3), 1.0); modal(a, 0.001, 1700, WOOD, 0.25, 90); write("chip-tick.wav", fades(a, 0, 40), -8); }
// slab-scrape: concrete grinding against the base as it moves, 0.9 s
{ const a = len(0.9), n = svf(noise(a.length, 15061), t => 500 + 700 * t, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t / 0.08) * Math.exp(-t * 2.2) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 23 * t)); }
  write("slab-scrape.wav", fades(a, 0, 150), -9); }
