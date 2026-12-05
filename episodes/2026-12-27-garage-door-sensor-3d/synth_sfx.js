// Procedural garage-door-sensor foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept from sewer-cleanout: deny-thud, studio-hum, yard-air, water-drip, rain-patter, crumble. New: opener-motor, door-rumble, relay-click, beam-tone, ball-bounce, car-idle, bucket-thunk, door-thud, board-clatter, gear-whir, garage-hum.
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
// water-drip: one drop landing on wood, 0.3 s
{ const a = len(0.3); blips(a, 1, 0.0, 0.01, 1100, 1250, 0.6, 6161, 32); thump(a, 0.0, 300, 0.15, 60); write("water-drip.wav", fades(a, 0, 60), -6); }
// rain-patter: light rain on a roof and wires, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 7151), 3500, 0.7); for (let i = 0; i < a.length; i++) a[i] = 0.35 * n[i];
  blips(a, 70, 0, 2.9, 1800, 3200, 0.25, 7152, 60); write("rain-patter.wav", fades(a, 300, 300), -16); }
// crumble: dry clay / mortar bits trickling down, 1.2 s
{ const a = len(1.2), r = rng(9301);
  for (let k = 0; k < 60; k++) { const t0 = 1.0 * Math.pow(Math.abs(r()), 1.6), f = 1500 + 2500 * Math.abs(r());
    modal(a, t0, f, [[1, 1, 1], [2.3, 0.4, 2]], 0.18 * (1 - t0), 90); }
  add(a, svf(noise(a.length, 9302), 1800, 0.6), 0.25); write("crumble.wav", fades(a, 5, 200), -8); }
// ---------- new for garage-door-sensor ----------
// opener-motor: the ceiling opener running (motor whine + chain/belt buzz), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 13101), 900, 0.4); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (118 + 3 * Math.sin(2 * Math.PI * 0.5 * t)) / SR; a[i] = 0.35 * Math.sin(p) + 0.18 * Math.sin(2 * p) + 0.1 * Math.sin(3 * p) + 0.25 * n[i]; }
  write("opener-motor.wav", fades(a, 200, 300), -16); }
// door-rumble: steel panels rolling in the tracks (rollers ticking over joints + low rumble), 3 s (loops)
{ const a = len(3), l = svf(noise(a.length, 13201), 140, 0.5, "low"), r = rng(13202);
  for (let i = 0; i < a.length; i++) a[i] = 0.8 * l[i];
  for (let k = 0; k < 18; k++) modal(a, 2.9 * Math.abs(r()), 700 + 500 * Math.abs(r()), METAL, 0.12, 60);
  write("door-rumble.wav", fades(a, 200, 300), -14); }
// relay-click: the opener's relay switching direction, 0.3 s
{ const a = len(0.3); modal(a, 0, 2400, METAL, 0.6, 120); thump(a, 0, 160, 0.3, 60); modal(a, 0.06, 1800, METAL, 0.3, 140); write("relay-click.wav", fades(a, 0, 60), -6); }
// beam-tone: a soft electronic tone for the infrared beam, 2 s (loops)
{ const a = len(2); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * 1320 / SR; a[i] = 0.2 * Math.sin(p) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 4 * t)); }
  write("beam-tone.wav", fades(a, 200, 200), -30); }
// ball-bounce: a rubber ball rolling and bouncing on concrete, 1.4 s
{ const a = len(1.4); [0, 0.32, 0.58, 0.8, 0.98].forEach((t0, k) => { thump(a, t0, 180 - 15 * k, 0.6 * Math.pow(0.75, k), 30); add(a, svf(noise(SR * 0.03, 13301 + k), 2500, 0.5), 0.15 * Math.pow(0.75, k), t0); });
  write("ball-bounce.wav", fades(a, 0, 200), -6); }
// car-idle: a car idling and rolling back slowly, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 13401), 220, 0.5, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * 34 / SR; a[i] = 0.5 * n[i] + 0.3 * Math.sin(p) * (0.8 + 0.2 * Math.sin(2 * Math.PI * 17 * t)); }
  write("car-idle.wav", fades(a, 300, 300), -14); }
// bucket-thunk: a plastic bucket set down on concrete, 0.5 s
{ const a = len(0.5); thump(a, 0, 210, 0.7, 25); modal(a, 0, 620, [[1, 1, 1], [2.3, 0.4, 2]], 0.3, 30); write("bucket-thunk.wav", fades(a, 0, 100), -5); }
// door-thud: a steel door bottom hitting a wooden plank (dull hit + panel ring), 0.9 s
{ const a = len(0.9); thump(a, 0, 85, 1, 9); modal(a, 0, 340, METAL, 0.35, 12); add(a, svf(noise(SR * 0.05, 13501), 1500, 0.5), 0.4); write("door-thud.wav", fades(a, 0, 150), -3); }
// board-clatter: a 2x4 dropped flat on concrete, 0.8 s
{ const a = len(0.8); thump(a, 0, 140, 0.8, 22); modal(a, 0, 520, [[1, 1, 1], [2.6, 0.4, 2]], 0.4, 25); thump(a, 0.12, 160, 0.35, 30); modal(a, 0.2, 560, [[1, 1, 1]], 0.15, 40);
  write("board-clatter.wav", fades(a, 0, 150), -4); }
// gear-whir: the opener's worm gear spinning (close up), 2 s (loops)
{ const a = len(2), r = rng(13601); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 240 / SR; a[i] = 0.25 * Math.sin(p) + 0.12 * Math.sin(3.01 * p); }
  for (let k = 0; k < 60; k++) modal(a, 1.95 * Math.abs(r()), 3000 + 1500 * Math.abs(r()), METAL, 0.03, 120);
  write("gear-whir.wav", fades(a, 150, 200), -16); }
// garage-hum: quiet garage room tone, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 13991), 380, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; a[i] = 0.7 * n[i] + 0.04 * Math.sin(p); }
  write("garage-hum.wav", fades(a, 400, 400), -27); }
