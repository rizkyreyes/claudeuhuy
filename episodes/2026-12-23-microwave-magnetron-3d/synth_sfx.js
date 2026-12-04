// Procedural microwave foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, studio-hum, room-tone. New: mw-hum, hv-buzz, magnetron-whine, wave-zap, turntable, molecule-fizz, switch-click, door-pop, beep, drip.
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
// room-tone: quiet kitchen, 4 s (loops)
{ const a = len(4), l = svf(noise(a.length, 7201), 220, 0.7, "low"), h = svf(noise(a.length, 7202), 1800, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.9 * l[i] + 0.08 * h[i]; write("room-tone.wav", fades(a, 400, 400), -30); }
// mw-hum: a running microwave (60 Hz transformer hum + fan air), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 9101), 900, 0.5); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 120 / SR; a[i] = 0.5 * Math.sin(p) + 0.18 * Math.sin(2 * p) + 0.08 * Math.sin(3 * p) + 0.35 * n[i]; } write("mw-hum.wav", fades(a, 300, 300), -16); }
// hv-buzz: high-voltage transformer energising (buzz swelling in), 1.2 s
{ const a = len(1.2); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * 120 / SR; const sq = Math.sign(Math.sin(p)) * 0.4 + Math.sin(p) * 0.6; a[i] = sq * Math.min(1, t / 0.25) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 6 * t)); }
  write("hv-buzz.wav", fades(a, 10, 250), -10); }
// magnetron-whine: thin electric whine + shimmer, 2 s (loops)
{ const a = len(2); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (2200 + 40 * Math.sin(2 * Math.PI * 3 * t)) / SR; a[i] = 0.25 * Math.sin(p) + 0.1 * Math.sin(1.5 * p); }
  add(a, svf(noise(a.length, 9121), 4000, 0.3), 0.15); write("magnetron-whine.wav", fades(a, 200, 200), -18); }
// wave-zap: a soft sci-fi pulse for the waves leaving the antenna, 0.6 s
{ const a = len(0.6); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (1800 * Math.exp(-t * 5) + 300) / SR; a[i] = Math.sin(p) * Math.exp(-t * 6); } write("wave-zap.wav", fades(a, 5, 120), -9); }
// turntable: the plate motor turning (low rumble + slow tick), 3 s (loops)
{ const a = len(3), l = svf(noise(a.length, 9131), 120, 0.7, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.7 * l[i]; for (let k = 0; k < 3; k++) modal(a, k, 700, METAL, 0.05, 40); write("turntable.wav", fades(a, 300, 300), -20); }
// molecule-fizz: busy crackle for the flipping molecules, 2 s (loops)
{ const a = len(2); blips(a, 160, 0, 1.95, 1500, 4200, 0.15, 9141, 60); add(a, svf(noise(a.length, 9142), 3000, 0.3), 0.08); write("molecule-fizz.wav", fades(a, 150, 150), -14); }
// switch-click: a micro switch opening (sharp click), 0.25 s
{ const a = len(0.25); add(a, svf(noise(SR * 0.004, 9151), 5000, 0.3), 1.0); modal(a, 0.001, 3200, METAL, 0.3, 90); write("switch-click.wav", fades(a, 0, 50), -6); }
// door-pop: the microwave door latch releasing + door swing, 0.7 s
{ const a = len(0.7); thump(a, 0, 140, 0.8, 30); modal(a, 0.0, 1400, METAL, 0.3, 30); add(a, svf(noise(SR * 0.4, 9161), 600, 0.6), 0.2, 0.1); write("door-pop.wav", fades(a, 0, 120), -6); }
// beep: the classic three-tone done beep (one tone), 0.35 s
{ const a = len(0.35); let p = 0; for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 2000 / SR; a[i] = Math.sign(Math.sin(p)) * 0.5 * (i < SR * 0.3 ? 1 : 0); } write("beep.wav", fades(a, 5, 40), -14); }
// drip: a condensation drop hitting the glass plate, 0.3 s
{ const a = len(0.3); blips(a, 1, 0.0, 0.01, 1300, 1500, 0.6, 9171, 32); write("drip.wav", fades(a, 0, 60), -8); }
