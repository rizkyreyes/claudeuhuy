// Procedural microwave foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, studio-hum, room-tone, button-beep. New: oven-hum, shell-clatter, wave-shimmer, pattern-lock, sizzle, spoon-clink, fan-whir, bowl-slide.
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
// studio-hum: dark studio bed for the macro sets, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8111), 260, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 55 / SR; a[i] = 0.7 * n[i] + 0.08 * Math.sin(p) + 0.04 * Math.sin(3 * p); }
  write("studio-hum.wav", fades(a, 400, 400), -26); }
// room-tone: quiet kitchen, 4 s (loops)
{ const a = len(4), l = svf(noise(a.length, 7201), 220, 0.7, "low"), h = svf(noise(a.length, 7202), 1800, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.9 * l[i] + 0.08 * h[i]; write("room-tone.wav", fades(a, 400, 400), -30); }
// mains-hum: quiet 60 Hz hum bed inside the module, 3 s (loops)
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// button-beep: the microwave keypad beep, 0.35 s
{ const a = len(0.35); [[0, 1860]].forEach(([t, f]) => { const i0 = Math.round(t * SR);
  for (let i = i0; i < i0 + SR * 0.22 && i < a.length; i++) { const u = (i - i0) / SR; a[i] += 0.5 * Math.sign(Math.sin(2 * Math.PI * f * u)) * 0.4 * Math.min(1, u / 0.004) * (u < 0.2 ? 1 : 0); } });
  write("button-beep.wav", fades(a, 2, 60), -14); }
// oven-hum: a running microwave (transformer hum + fan), 3.0 s (loops)
{ const a = len(3.0), n = svf(noise(a.length, 16001), 900, 0.5), l = svf(noise(a.length, 16002), 200, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 120 / SR; a[i] = 0.35 * Math.sin(p) + 0.18 * Math.sin(2 * p) + 0.25 * n[i] + 0.4 * l[i]; } write("oven-hum.wav", fades(a, 200, 300), -18); }
// shell-clatter: sheet-metal panels landing on the counter, 1.0 s
{ const a = len(1.0); const r = rng(16011);
  [0, 0.1, 0.2, 0.33].forEach((t, k) => { add(a, svf(noise(SR * 0.01, 16012 + k), 2200, 0.4), 0.9 * Math.pow(0.6, k), t); modal(a, t + 0.001, 520 + 140 * r(), METAL, 0.45 * Math.pow(0.6, k), 12); });
  write("shell-clatter.wav", fades(a, 0, 200), -5); }
// wave-shimmer: an airy electric shimmer for the bouncing microwaves, 1.6 s
{ const a = len(1.6); [0, 0.15, 0.32, 0.5].forEach((t, k) => modal(a, t, [2093, 2637, 3136, 3951][k], [[1, 1, 1], [1.5, 0.4, 1.4]], 0.18, 3)); add(a, svf(noise(a.length, 16021), 7000, 0.3), 0.08);
  write("wave-shimmer.wav", fades(a, 40, 400), -13); }
// pattern-lock: a soft low "thunk" + chime when the waves lock into place, 0.8 s
{ const a = len(0.8); thump(a, 0.0, 90, 0.7, 9); modal(a, 0.01, 1318, [[1, 1, 1], [2.0, 0.3, 1.6]], 0.2, 5); write("pattern-lock.wav", fades(a, 0, 200), -7); }
// sizzle: hot food crackle, 1.4 s (loops)
{ const a = len(1.4); add(a, svf(noise(a.length, 16031), 6000, 0.3), 0.35); blips(a, 90, 0, 1.35, 3000, 8000, 0.12, 16032, 260);
  for (let i = 0; i < a.length; i++) a[i] *= 0.7 + 0.3 * Math.sin(2 * Math.PI * 3 * i / SR); write("sizzle.wav", fades(a, 120, 250), -14); }
// spoon-clink: a spoon against a ceramic bowl, 0.5 s
{ const a = len(0.5); add(a, svf(noise(SR * 0.002, 16041), 6000, 0.3), 0.6); modal(a, 0.001, 2350, [[1, 1, 1], [2.4, 0.5, 1.4], [4.6, 0.25, 2]], 0.4, 10); write("spoon-clink.wav", fades(a, 0, 150), -9); }
// fan-whir: the stirrer fan, 2.0 s (loops)
{ const a = len(2.0), n = svf(noise(a.length, 16051), t => 1400 + 300 * Math.sin(2 * Math.PI * 6 * t), 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.8 + 0.2 * Math.sin(2 * Math.PI * 24 * t)); } write("fan-whir.wav", fades(a, 200, 300), -15); }
// bowl-slide: ceramic sliding on glass, 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 16061), 2600, 0.6);
  for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.sin(Math.PI * i / a.length) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 40 * i / SR)); write("bowl-slide.wav", fades(a, 20, 150), -11); }
