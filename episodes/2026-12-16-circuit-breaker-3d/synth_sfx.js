// Procedural circuit-breaker foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud. New: room-hum, breaker-snap, breaker-flip, heater-fan, microwave-hum, current-hum, heat-tick, latch-click, spring-twang,
// spark-crackle, arc-buzz, magnet-thunk, big-thud.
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
// room-hum: quiet room tone with a faint 60 Hz mains hum, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 4101), 320, 0.6, "low"); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 60 / SR; a[i] = 0.8 * n[i] + 0.04 * Math.sin(ph) + 0.03 * Math.sin(3 * ph); }
  write("room-hum.wav", fades(a, 400, 400), -24); }
// breaker-snap: the trip: hard plastic clack + metal ring + body thump, 0.45 s
{ const a = len(0.45); add(a, svf(noise(SR * 0.006, 4111), 3000, 0.35), 1.0); modal(a, 0.002, 1350, METAL, 0.45, 38);
  thump(a, 0, 110, 0.5, 30); add(a, svf(noise(SR * 0.004, 4112), 1800, 0.4), 0.5, 0.035); write("breaker-snap.wav", fades(a, 0, 60), -3); }
// breaker-flip: the handle pushed OFF/ON (stiff click), 0.3 s
{ const a = len(0.3); add(a, svf(noise(SR * 0.005, 4121), 2400, 0.4), 1.0); modal(a, 0.003, 900, [[1, 1, 1], [2.3, 0.4, 1.8]], 0.35, 45);
  add(a, svf(noise(SR * 0.003, 4122), 3200, 0.4), 0.6, 0.05); write("breaker-flip.wav", fades(a, 0, 60), -5); }
// heater-fan: small fan whir + element tick, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 4131), 700, 0.7); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 47 / SR; a[i] = n[i] * (0.75 + 0.25 * Math.sin(ph)); }
  write("heater-fan.wav", fades(a, 300, 300), -16); }
// microwave-hum: transformer buzz (120 Hz + harmonics) + fan, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 4141), 500, 0.6); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 120 / SR; a[i] = 0.35 * Math.sin(ph) + 0.18 * Math.sin(2 * ph) + 0.12 * Math.sign(Math.sin(3 * ph)) * 0.3 + 0.5 * n[i]; }
  write("microwave-hum.wav", fades(a, 200, 300), -14); }
// current-hum: electric line buzz (60 Hz family), 2 s (loops)
{ const a = len(2), n = svf(noise(a.length, 4151), 2400, 0.5); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 60 / SR; a[i] = 0.5 * Math.sin(2 * ph) + 0.25 * Math.sin(4 * ph) + 0.15 * Math.sin(6 * ph) + 0.08 * n[i]; }
  write("current-hum.wav", fades(a, 150, 150), -14); }
// heat-tick: metal ticking as the strip warms (sparse dry ticks), 2.4 s
{ const a = len(2.4), r = rng(4161);
  for (let k = 0; k < 14; k++) { const t = 0.1 + 2.1 * Math.pow(k / 14, 0.8) + 0.04 * r(); modal(a, t, 2600 + 700 * Math.abs(r()), [[1, 1, 1], [2.9, 0.3, 2]], 0.25 + 0.2 * Math.abs(r()), 120); }
  write("heat-tick.wav", fades(a, 0, 150), -8); }
// latch-click: small steel latch letting go, 0.3 s
{ const a = len(0.3); modal(a, 0.002, 2900, METAL, 0.6, 60); add(a, svf(noise(SR * 0.003, 4171), 4200, 0.4), 0.6); write("latch-click.wav", fades(a, 0, 60), -6); }
// spring-twang: a spring pulling the arm (boing with falling pitch), 0.6 s
{ const a = len(0.6);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = Math.sin(2 * Math.PI * (380 - 120 * t) * t + 2.5 * Math.sin(2 * Math.PI * 22 * t)) * Math.exp(-t * 8); }
  write("spring-twang.wav", fades(a, 2, 100), -9); }
// spark-crackle: the short circuit (bang + crackle), 1.2 s
{ const a = len(1.2), r = rng(4181); thump(a, 0, 70, 0.8, 18); add(a, svf(noise(SR * 0.02, 4182), 3000, 0.3), 1.0);
  for (let k = 0; k < 70; k++) { const t = 0.02 + 0.9 * Math.pow(Math.abs(r()), 1.6), i0 = Math.round(t * SR);
    for (let i = i0; i < i0 + 120 && i < a.length; i++) a[i] += 0.5 * r() * Math.exp(-(i - i0) / 25) * Math.exp(-t * 2.5); }
  write("spark-crackle.wav", fades(a, 0, 150), -3); }
// arc-buzz: the arc across the gap (harsh 120 Hz rasp + crackle), 2.5 s
{ const a = len(2.5), r = rng(4191), n = svf(noise(a.length, 4192), 3500, 0.4); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; ph += 2 * Math.PI * (120 + 8 * Math.sin(2 * Math.PI * 7 * t)) / SR;
    const saw = ((ph / (2 * Math.PI)) % 1) * 2 - 1; a[i] = 0.45 * saw + 0.35 * n[i] * (Math.abs(r()) > 0.85 ? 1.8 : 0.6); }
  write("arc-buzz.wav", fades(a, 10, 400), -7); }
// magnet-thunk: plunger yanked into the coil (metal thunk), 0.4 s
{ const a = len(0.4); thump(a, 0, 90, 0.9, 22); modal(a, 0.004, 700, METAL, 0.4, 30); add(a, svf(noise(SR * 0.004, 4201), 1600, 0.5), 0.5);
  write("magnet-thunk.wav", fades(a, 0, 60), -4); }
// big-thud: a heavy plastic breaker landing on a wood floor + a small bounce, 0.9 s
{ const a = len(0.9); thump(a, 0, 70, 1.0, 12); add(a, svf(noise(SR * 0.03, 4211), 900, 0.5, "low"), 0.7); thump(a, 0.22, 85, 0.35, 16);
  modal(a, 0.0, 420, [[1, 1, 1], [2.2, 0.4, 1.7]], 0.25, 20); write("big-thud.wav", fades(a, 0, 120), -4); }
