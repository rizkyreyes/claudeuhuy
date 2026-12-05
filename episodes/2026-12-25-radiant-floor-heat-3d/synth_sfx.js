// Procedural heated-floor foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, studio-hum, room-tone, winter-wind. New: water-flow, boiler-ignite, valve-click, warm-swell, hot-hiss, clock-fast, vent-blow, fire-crackle, wood-thunk, tube-swish.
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
const WOOD = [[1, 1, 1], [2.3, 0.45, 1.8], [3.9, 0.25, 2.6], [6.1, 0.1, 3.5]];
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// studio-hum: dark studio bed for the cutaways, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8111), 260, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 55 / SR; a[i] = 0.7 * n[i] + 0.08 * Math.sin(p) + 0.04 * Math.sin(3 * p); }
  write("studio-hum.wav", fades(a, 400, 400), -26); }
// room-tone: quiet house, 4 s (loops)
{ const a = len(4), l = svf(noise(a.length, 7201), 220, 0.7, "low"), h = svf(noise(a.length, 7202), 1800, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.9 * l[i] + 0.08 * h[i]; write("room-tone.wav", fades(a, 400, 400), -30); }
// winter-wind: soft wind outside the window, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 9381), t => 500 + 250 * Math.sin(2 * Math.PI * 0.4 * t), 0.25);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * 0.25 * t + 1)); } write("winter-wind.wav", fades(a, 400, 400), -20); }
// water-flow: warm water moving through tubing (soft filtered gurgle), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 9501), t => 380 + 120 * Math.sin(2 * Math.PI * 0.7 * t), 0.35);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.75 + 0.25 * Math.sin(2 * Math.PI * 1.3 * t)); }
  blips(a, 30, 0.05, 2.9, 250, 600, 0.08, 9502, 40); write("water-flow.wav", fades(a, 300, 300), -20); }
// boiler-ignite: gas burner lighting (click + soft whoomp + burner roar tail), 1.4 s
{ const a = len(1.4); add(a, svf(noise(SR * 0.004, 9511), 5000, 0.3), 0.6); thump(a, 0.06, 60, 0.9, 6);
  const r = svf(noise(a.length, 9512), t => 300 + 500 * Math.min(1, t / 0.2), 0.5, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 0.6 * r[i] * Math.min(1, Math.max(0, (t - 0.05) / 0.15)) * Math.exp(-Math.max(0, t - 0.5) * 2.5); }
  write("boiler-ignite.wav", fades(a, 0, 200), -5); }
// valve-click: quarter-turn ball valve (metal detent click), 0.35 s
{ const a = len(0.35); add(a, svf(noise(SR * 0.003, 9521), 4500, 0.3), 0.9); modal(a, 0.001, 2100, METAL, 0.4, 55); modal(a, 0.06, 2600, METAL, 0.25, 70);
  write("valve-click.wav", fades(a, 0, 50), -6); }
// warm-swell: soft rising warm tone (heat spreading), 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 9531), t => 200 + 500 * t, 0.5, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR, env = Math.sin(Math.PI * Math.min(1, t / 1.6)); p += 2 * Math.PI * (110 + 30 * t) / SR;
    a[i] = env * (0.5 * n[i] + 0.25 * Math.sin(p) + 0.12 * Math.sin(1.5 * p)); }
  write("warm-swell.wav", fades(a, 100, 300), -10); }
// hot-hiss: a very hot radiator / steam hiss, 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 9541), 5200, 0.3);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t / 0.15) * (0.8 + 0.2 * Math.sin(2 * Math.PI * 6 * t)); }
  write("hot-hiss.wav", fades(a, 20, 300), -14); }
// clock-fast: a clock ticking fast (hours passing), 1.5 s
{ const a = len(1.5); for (let k = 0; k < 15; k++) { const t0 = 0.1 * k; add(a, svf(noise(SR * 0.002, 9551 + k), 3800, 0.3), 0.7, t0); modal(a, t0, k % 2 ? 1900 : 2300, METAL, 0.3, 120); }
  write("clock-fast.wav", fades(a, 0, 60), -8); }
// vent-blow: forced air rushing from a floor register, 3 s (loops)
{ const a = len(3), l = svf(noise(a.length, 9561), 180, 0.6, "low"), h = svf(noise(a.length, 9562), t => 900 + 200 * Math.sin(2 * Math.PI * 0.5 * t), 0.3); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 62 / SR; a[i] = 0.5 * l[i] + 0.6 * h[i] + 0.06 * Math.sin(p); } write("vent-blow.wav", fades(a, 300, 300), -16); }
// fire-crackle: wood fire (bed + pops), 3 s (loops)
{ const a = len(3), b = svf(noise(a.length, 9571), 400, 0.5, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.5 * b[i];
  blips(a, 40, 0.02, 2.9, 1200, 4200, 0.35, 9572, 160); blips(a, 12, 0.1, 2.8, 300, 700, 0.3, 9573, 60);
  write("fire-crackle.wav", fades(a, 200, 200), -12); }
// wood-thunk: a split log dropping onto stone, 0.5 s
{ const a = len(0.5); thump(a, 0, 90, 0.9, 16); modal(a, 0.001, 340, WOOD, 0.5, 30); add(a, svf(noise(SR * 0.01, 9581), 1800, 0.5), 0.5);
  write("wood-thunk.wav", fades(a, 0, 80), -6); }
// tube-swish: a soft swish for the tubing drawing itself, 0.9 s
{ const a = len(0.9), n = svf(noise(a.length, 9591), t => 600 + 2400 * t, 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 0.9); } write("tube-swish.wav", fades(a, 30, 150), -12); }
