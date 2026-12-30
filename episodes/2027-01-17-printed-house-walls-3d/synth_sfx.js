// Procedural foley for printed-house-walls-3d (48 kHz mono, deterministic). Run: node synth_sfx.js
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
// open site at dusk: soft wind (loop)
{ const a = len(8), n = noise(a.length, 901); const lo = svf(n, t => 230 + 90 * Math.sin(t * 0.8) + 40 * Math.sin(t * 2.1), 0.5), hi = svf(n, t => 760 + 260 * Math.sin(t * 0.6 + 1), 0.4); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] * (0.7 + 0.3 * Math.sin(t * 1.1)) + 0.22 * hi[i] * (0.5 + 0.5 * Math.sin(t * 1.7 + 2)); } write("site-wind.wav", a, -12); }
// gantry motors: steady hum with a slow whine (loop)
{ const a = len(6); for (let i = 0; i < a.length; i++) { const t = i / SR, w = 1 + 0.012 * Math.sin(2 * Math.PI * t / 3); a[i] = 0.5 * Math.sin(2 * Math.PI * 74 * t) + 0.28 * Math.sin(2 * Math.PI * 148 * t + 0.4) + 0.12 * Math.sin(2 * Math.PI * 418 * w * t) + 0.06 * Math.sin(2 * Math.PI * 836 * w * t); } add(a, svf(noise(a.length, 911), 520, 0.4), 0.30); write("gantry.wav", a, -11); }
// wet concrete pressed out of a nozzle: thick, grainy, pulsing (loop)
{ const a = len(6), n = noise(a.length, 921); const lo = svf(n, t => 210 + 60 * Math.sin(t * 9.4), 0.45), md = svf(n, t => 820 + 260 * Math.sin(t * 5.2 + 1), 0.35); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] * (0.75 + 0.25 * Math.sin(t * 11)) + 0.5 * md[i] * (0.6 + 0.4 * Math.sin(t * 7.3)); } blips(a, 60, 0, 5.8, 110, 260, 0.22, 923, 34); grains(a, 240, 0, 5.8, 2300, 0.22, 927, 0.008); write("squeeze.wav", a, -9); }
// one wet slap: a line of concrete lands
{ const a = len(0.7); thump(a, 0.02, 82, 0.9, 15); add(a, svf(noise(a.length, 931), t => 900 - 700 * t, 0.4), 0.8); env(a, t => Math.min(1, t * 90) * Math.exp(-t * 11)); write("splat.wav", fades(a, 0, 120), -5); }
// steel bar set down: long ringing rod
{ const a = len(1.6); modal(a, 0.03, 610, METAL, 0.6, 5.5); modal(a, 0.10, 845, METAL, 0.28, 7); modal(a, 0.17, 598, METAL, 0.18, 8); thump(a, 0.03, 120, 0.4, 22); write("rebar.wav", fades(a, 0, 300), -6); }
// wire ties snapped on, one after another
{ const a = len(1.0); for (let k = 0; k < 7; k++) modal(a, 0.02 + 0.07 * k, 1900 + 170 * (k % 3), METAL, 0.4, 42); write("ties.wav", fades(a, 0, 200), -9); }
// heavy timber dropped into place
{ const a = len(1.1); thump(a, 0.02, 74, 1, 11); modal(a, 0.02, 190, WOOD, 0.7, 18); modal(a, 0.09, 236, WOOD, 0.25, 24); grains(a, 40, 0.02, 0.3, 1500, 0.3, 941, 0.010); write("timber.wav", fades(a, 0, 200), -4); }
// roof trusses landing in a row
{ const a = len(1.6); for (let k = 0; k < 10; k++) { modal(a, 0.30 + 0.10 * k, 300 + 24 * (k % 4), WOOD, 0.5, 30); thump(a, 0.30 + 0.10 * k, 95, 0.35, 26); } write("trusses.wav", fades(a, 0, 200), -7); }
// ratchet on a nut, then it bites
{ const a = len(1.1); for (let k = 0; k < 13; k++) modal(a, 0.02 + 0.045 * k, 1500 + 60 * (k % 2), METAL, 0.3, 70); modal(a, 0.66, 420, METAL, 0.7, 14); thump(a, 0.66, 120, 0.6, 22); write("ratchet.wav", fades(a, 0, 200), -6); }
// clock: ticks that speed up
{ const a = len(1.8); let t = 0.02, d = 0.24; while (t < 1.7) { modal(a, t, 1750, WOOD, 0.5, 120); modal(a, t, 3200, [[1, 1, 1]], 0.12, 160); t += d; d = Math.max(0.055, d * 0.84); } write("clock.wav", fades(a, 0, 150), -8); }
// thick glue under a roller
{ const a = len(1.4), n = noise(a.length, 961); const b = svf(n, t => 480 + 220 * Math.sin(t * 17), 0.3); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = b[i] * (0.55 + 0.45 * Math.sin(t * 23)) * Math.sin(Math.PI * Math.min(1, t / 1.4)); } blips(a, 26, 0.1, 1.2, 190, 420, 0.3, 963, 40); write("roller.wav", fades(a, 60, 200), -8); }
// hardened concrete cracking, then sliding
{ const a = len(1.8); for (const [t, f] of [[0.02, 240], [0.13, 310], [0.22, 205]]) { modal(a, t, f, STONE, 0.7, 26); thump(a, t, 90, 0.5, 20); } const b = svf(noise(a.length, 971), t => 420 + 200 * Math.sin(t * 13), 0.35); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 0.5 * b[i] * Math.max(0, Math.min(1, (t - 0.25) * 5)) * Math.exp(-Math.max(0, t - 0.9) * 5); } grains(a, 150, 0.05, 1.5, 2600, 0.5, 973, 0.008); write("crack.wav", fades(a, 0, 300), -4); }
// foam filling a gap
{ const a = len(2.0); add(a, svf(noise(a.length, 981), t => 2600 - 700 * t, 0.6), 0.8); env(a, t => Math.min(1, t * 6) * Math.exp(-Math.max(0, t - 1.2) * 4)); grains(a, 160, 0.05, 1.7, 3400, 0.3, 983, 0.006); write("foam.wav", fades(a, 40, 300), -12); }
// router: soft double pulse
{ const a = len(1.4); for (const t of [0.02, 0.48, 0.94]) { modal(a, t, 660, [[1, 1, 1], [2, 0.25, 1.5]], 0.5, 9); modal(a, t + 0.07, 880, [[1, 1, 1]], 0.25, 11); } write("pulse.wav", fades(a, 5, 200), -13); }
