// Procedural power-into-house foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, studio-hum. New: street-evening, line-hum, breaker-clack, breaker-snap, current-zap, rain-patter, rod-hammer, power-down, power-up, meter-whir.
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
// street-evening: soft outdoor air + distant wash, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 7101), t => 700 + 250 * Math.sin(2 * Math.PI * t * 0.3), 0.5), l = svf(noise(a.length, 7102), 160, 0.7, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.45 * n[i] + 0.8 * l[i]; write("street-evening.wav", fades(a, 400, 400), -27); }
// line-hum: transformer 60 Hz hum with 120/240 Hz buzz, 2.4 s
{ const a = len(2.4); let p = 0; const n = svf(noise(a.length, 7111), 240, 4.0);
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * 120 / SR; a[i] = (0.5 * Math.sin(p) + 0.25 * Math.sin(2 * p) + 0.12 * Math.sign(Math.sin(p)) * 0.4 + 0.2 * n[i]) * Math.min(1, t / 0.3); }
  write("line-hum.wav", fades(a, 50, 400), -12); }
// breaker-clack: a big main breaker handle snapping over, 0.45 s
{ const a = len(0.45); add(a, svf(noise(SR * 0.008, 7121), 2600, 0.3), 0.9); modal(a, 0.004, 700, METAL, 0.35, 22); thump(a, 0.0, 140, 0.6, 26);
  add(a, svf(noise(SR * 0.006, 7122), 3200, 0.3), 0.5, 0.05); write("breaker-clack.wav", fades(a, 0, 80), -3); }
// breaker-snap: a small breaker clipping onto the bus bar, 0.35 s
{ const a = len(0.35); add(a, svf(noise(SR * 0.005, 7131), 3800, 0.3), 1.0); modal(a, 0.002, 1500, METAL, 0.25, 30); thump(a, 0.0, 220, 0.3, 40); write("breaker-snap.wav", fades(a, 0, 60), -4); }
// current-zap: an electric surge along a wire (buzzy rising sweep), 0.9 s
{ const a = len(0.9); let p = 0; const n = svf(noise(a.length, 7141), t => 2000 + 3000 * t, 0.6);
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (120 + 240 * t) / SR; a[i] = (0.4 * Math.sign(Math.sin(p)) * 0.5 + 0.5 * n[i]) * Math.sin(Math.PI * t / 0.9); }
  write("current-zap.wav", fades(a, 10, 150), -10); }
// rain-patter: light rain on a roof and wires, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7151), 3500, 0.7); for (let i = 0; i < a.length; i++) a[i] = 0.35 * n[i];
  blips(a, 70, 0, 2.9, 1800, 3200, 0.25, 7152, 60); write("rain-patter.wav", fades(a, 300, 300), -16); }
// rod-hammer: a steel rod driven into dirt (three heavy dull hits), 1.6 s
{ const a = len(1.6); for (const t of [0.0, 0.5, 1.0]) { thump(a, t, 70, 0.9, 14); modal(a, t, 520, METAL, 0.25, 10); add(a, svf(noise(SR * 0.05, 7161 + t * 10), 500, 0.5, "low"), 0.6, t); }
  write("rod-hammer.wav", fades(a, 0, 150), -3); }
// power-down: everything goes dark (falling hum + thump), 1.2 s
{ const a = len(1.2); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (120 * Math.exp(-t * 2.2) + 20) / SR; a[i] = 0.6 * Math.sin(p) * Math.exp(-t * 2.5); }
  thump(a, 0, 60, 0.5, 9); write("power-down.wav", fades(a, 0, 150), -6); }
// power-up: lights back on (rising hum), 0.9 s
{ const a = len(0.9); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (40 + 100 * Math.min(1, t / 0.6)) / SR; a[i] = 0.5 * Math.sin(p) * Math.min(1, t / 0.5) * Math.exp(-Math.max(0, t - 0.6) * 6); }
  write("power-up.wav", fades(a, 0, 150), -8); }
// meter-whir: the meter counting (soft digital ticks + whir), 1.4 s
{ const a = len(1.4), n = svf(noise(a.length, 7171), 1200, 0.3);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.25 * n[i] * Math.sin(Math.PI * t / 1.4); }
  for (let k = 0; k < 8; k++) modal(a, k * 0.17, 2400, METAL, 0.2, 60); write("meter-whir.wav", fades(a, 20, 150), -9); }
