// Procedural gas foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, studio-hum, yard-air, room-tone. New: gas-flow, burner-light, torch-roar, burner-off, spring-creak, valve-seat, relief-hiss, meter-stroke, drop-plink, dusk-air, low-boom.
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
// room-tone: quiet house interior, 4 s (loops)
{ const a = len(4), l = svf(noise(a.length, 7201), 220, 0.7, "low"), h = svf(noise(a.length, 7202), 1800, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.9 * l[i] + 0.08 * h[i]; write("room-tone.wav", fades(a, 400, 400), -30); }
// gas-flow: pressurised gas rushing through a pipe (airy hiss + low rumble), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 8211), t => 2400 + 300 * Math.sin(2 * Math.PI * t * 0.6), 0.3), l = svf(noise(a.length, 8212), 140, 0.6, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.45 * n[i] + 0.8 * l[i]; write("gas-flow.wav", fades(a, 300, 300), -16); }
// burner-light: igniter clicks + soft whoomph as the flame catches, 0.9 s
{ const a = len(0.9); for (let k = 0; k < 3; k++) add(a, svf(noise(SR * 0.004, 8221 + k), 4500, 0.3), 0.8, k * 0.09);
  const w = svf(noise(SR * 0.6, 8224), t => 300 + 900 * Math.exp(-t * 6), 0.5); for (let i = 0; i < w.length; i++) w[i] *= Math.sin(Math.PI * Math.min(1, i / (SR * 0.6)));
  add(a, w, 1.0, 0.27); write("burner-light.wav", fades(a, 0, 120), -6); }
// torch-roar: a burner running far too hot (roaring, fluttering), 2 s (loops)
{ const a = len(2), n = svf(noise(a.length, 8231), 500, 0.5), l = svf(noise(a.length, 8232), 90, 0.7, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (0.6 * n[i] + 0.9 * l[i]) * (0.75 + 0.25 * Math.sin(2 * Math.PI * 13 * t)); } write("torch-roar.wav", fades(a, 150, 200), -6); }
// burner-off: knob click + the flame dying with a soft puff, 0.5 s
{ const a = len(0.5); modal(a, 0, 2200, METAL, 0.3, 60); const p = svf(noise(SR * 0.3, 8241), 700, 0.5); for (let i = 0; i < p.length; i++) p[i] *= Math.exp(-i / SR * 12);
  add(a, p, 0.7, 0.05); write("burner-off.wav", fades(a, 0, 80), -8); }
// spring-creak: coil spring compressing/extending (metallic twang + creak), 0.8 s
{ const a = len(0.8); modal(a, 0, 420, [[1, 1, 1], [2.1, 0.6, 1.4], [3.3, 0.3, 2]], 0.4, 6); const c = svf(noise(SR * 0.4, 8251), t => 1200 + 800 * t, 0.2);
  add(a, c, 0.15, 0.02); write("spring-creak.wav", fades(a, 5, 150), -8); }
// valve-seat: the rubber disc closing on the orifice (soft thock), 0.4 s
{ const a = len(0.4); thump(a, 0, 160, 0.9, 30); add(a, svf(noise(SR * 0.02, 8261), 1800, 0.5), 0.4); write("valve-seat.wav", fades(a, 0, 80), -5); }
// relief-hiss: gas venting through a screened port (sharp hiss), 2 s
{ const a = len(2), n = svf(noise(a.length, 8271), 5200, 0.25);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t / 0.05) * (0.8 + 0.2 * Math.sin(2 * Math.PI * 7 * t)); } write("relief-hiss.wav", fades(a, 10, 400), -9); }
// meter-stroke: one chamber stroke in the meter (soft leather flap + tick), 0.4 s
{ const a = len(0.4); thump(a, 0, 110, 0.6, 25); modal(a, 0.02, 1800, METAL, 0.12, 50); add(a, svf(noise(SR * 0.08, 8281), 900, 0.6), 0.25); write("meter-stroke.wav", fades(a, 0, 80), -8); }
// drop-plink: an odorant drop landing in the line, 0.35 s
{ const a = len(0.35); blips(a, 1, 0.0, 0.01, 1500, 1700, 0.6, 8291, 30); write("drop-plink.wav", fades(a, 0, 60), -8); }
// dusk-air: evening outdoor air (very soft, low), 4 s (loops)
{ const a = len(4), l = svf(noise(a.length, 8301), 150, 0.7, "low"), h = svf(noise(a.length, 8302), 3000, 0.3);
  for (let i = 0; i < a.length; i++) a[i] = 0.9 * l[i] + 0.05 * h[i]; write("dusk-air.wav", fades(a, 400, 400), -28); }
// low-boom: distant, muffled low thud (the 1937 beat; no blast sound), 1.6 s
{ const a = len(1.6); thump(a, 0.0, 38, 1.0, 3.5); add(a, svf(noise(SR * 1.2, 8311), 120, 0.6, "low"), 0.5); write("low-boom.wav", fades(a, 0, 400), -6); }
