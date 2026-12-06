// Procedural tamper-resistant-outlet foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept from retaining-wall-3d: deny-thud, studio-hum. New: room-air, plug-thunk, metal-tick, shutter-slide, shutter-click, plug-seat, spring-boing, mains-hum, cap-pop, plastic-clatter, shutter-jam, light-tick.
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
// room-air: quiet living-room tone (fridge-like low hum + air), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 7101), 700, 0.5), l = svf(noise(a.length, 7102), 140, 0.7, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; a[i] = 0.25 * n[i] + 0.8 * l[i] + 0.03 * Math.sin(p); }
  write("room-air.wav", fades(a, 400, 400), -28); }
// plug-thunk: plastic plug blades hit a closed shutter and stop, 0.7 s
{ const a = len(0.7); add(a, svf(noise(1800, 31), 1800, 0.5), 0.9); modal(a, 0.002, 620, [[1, 1, 1], [2.3, 0.5, 1.8], [4.1, 0.25, 2.6]], 0.5, 45); thump(a, 0, 140, 0.6, 22);
  write("plug-thunk.wav", fades(a, 0, 60), -5); }
// metal-tick: a hairpin / paperclip tip touches plastic, 0.3 s
{ const a = len(0.3); modal(a, 0, 3400, METAL, 0.6, 60); add(a, svf(noise(500, 41), 5000, 0.4, "high"), 0.4); write("metal-tick.wav", fades(a, 0, 30), -8); }
// shutter-slide: small plastic slide under spring load, 0.5 s
{ const a = len(0.5), n = svf(noise(a.length, 51), t => 1400 + 2200 * t, 0.35);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * Math.min(1, t / 0.45)) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 90 * t)); }
  write("shutter-slide.wav", fades(a, 10, 60), -10); }
// shutter-click: the shutter snaps back (spring) / latches, 0.25 s
{ const a = len(0.25); add(a, svf(noise(400, 61), 3000, 0.4), 1); modal(a, 0.001, 1900, [[1, 1, 1], [2.7, 0.4, 2]], 0.4, 90); write("shutter-click.wav", fades(a, 0, 30), -6); }
// plug-seat: satisfying two-stage click as the blades grip the contacts, 0.45 s
{ const a = len(0.45); add(a, svf(noise(500, 71), 2600, 0.4), 0.8); modal(a, 0.002, 1500, METAL, 0.35, 70);
  add(a, svf(noise(600, 72), 1700, 0.4), 1, 0.07); modal(a, 0.072, 1150, METAL, 0.45, 55); thump(a, 0.07, 120, 0.5, 30);
  write("plug-seat.wav", fades(a, 0, 50), -5); }
// spring-boing: little coil spring compress/release, 0.6 s
{ const a = len(0.6); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR, f = 420 + 260 * Math.sin(2 * Math.PI * 9 * t) * Math.exp(-t * 3); p += 2 * Math.PI * f / SR; a[i] = Math.sin(p) * Math.exp(-t * 6) * Math.min(1, t * 200); }
  write("spring-boing.wav", fades(a, 0, 80), -12); }
// mains-hum: 60 Hz electrical hum with harmonics + slight buzz, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 81), 2400, 0.3); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; const s = Math.sin(p); a[i] = 0.5 * Math.sin(2 * p) + 0.3 * Math.sin(3 * p) + 0.2 * Math.sin(5 * p) + 0.06 * n[i] * Math.abs(s); }
  write("mains-hum.wav", fades(a, 300, 300), -20); }
// cap-pop: plastic outlet cap pulled out, 0.35 s
{ const a = len(0.35); add(a, svf(noise(900, 91), 1100, 0.5), 1); thump(a, 0, 220, 0.7, 30); modal(a, 0.004, 900, [[1, 1, 1], [2.4, 0.4, 2]], 0.3, 60);
  write("cap-pop.wav", fades(a, 0, 40), -5); }
// plastic-clatter: small cap bouncing on a wood floor, 0.9 s
{ const a = len(0.9); [[0, 1], [0.16, 0.6], [0.29, 0.38], [0.39, 0.22], [0.46, 0.12], [0.51, 0.07]].forEach(([t, g], k) => {
    add(a, svf(noise(700, 101 + k), 1600 + 300 * k, 0.5), 0.8 * g, t); modal(a, t, 1050 + 40 * k, [[1, 1, 1], [2.6, 0.5, 2]], 0.35 * g, 70); thump(a, t, 160, 0.3 * g, 35); });
  write("plastic-clatter.wav", fades(a, 0, 60), -6); }
// shutter-jam: shutter tips and binds against its stop (plastic crunch + low knock), 0.5 s
{ const a = len(0.5); add(a, svf(noise(2400, 111), t => 900 - 500 * t, 0.4), 0.9); thump(a, 0.02, 90, 0.8, 18); modal(a, 0.02, 480, [[1, 1, 1], [2.2, 0.5, 2]], 0.4, 40);
  write("shutter-jam.wav", fades(a, 0, 60), -4); }
// light-tick: soft electric tick as an outlet lights up gold, 0.35 s
{ const a = len(0.35); modal(a, 0, 2200, [[1, 1, 1], [2, 0.3, 1.5]], 0.5, 18); add(a, svf(noise(300, 121), 4000, 0.4, "high"), 0.3); write("light-tick.wav", fades(a, 0, 60), -12); }
