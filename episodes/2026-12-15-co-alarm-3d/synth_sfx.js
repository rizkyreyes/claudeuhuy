// Procedural CO-alarm foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud. New: night-room, burner-roar, engine-idle, heartbeat, blood-flow, plastic-pop, screw-clink, fizz, zap-hum, current-rise, water-blip, alarm-beep, flip-clack.
// gas-hiss, crack-stinger, wood-creak, crumble, plastic-slide.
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
// night-room: quiet house at night (low room tone + faint fridge hum), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 3101), 300, 0.6, "low"); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 60 / SR; a[i] = 0.8 * n[i] + 0.05 * Math.sin(ph) + 0.03 * Math.sin(2 * ph); }
  write("night-room.wav", fades(a, 400, 400), -24); }
// burner-roar: gas burner lighting (whoomp + roar), 2 s
{ const a = len(2), n = svf(noise(a.length, 3111), t => 200 + 500 * Math.min(1, t * 4), 0.7, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t * 8) * (t < 1.4 ? 1 : Math.max(0, 1 - (t - 1.4) / 0.6)); }
  thump(a, 0, 55, 0.6, 8); write("burner-roar.wav", fades(a, 5, 200), -8); }
// engine-idle: small engine idling (generator / car), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 3121), 500, 0.5); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 28 / SR; const pulse = Math.pow(Math.max(0, Math.sin(ph)), 6); a[i] = 0.7 * pulse * (0.6 + 0.4 * n[i]) + 0.25 * n[i]; }
  write("engine-idle.wav", fades(a, 200, 200), -10); }
// heartbeat: lub-dub, 1.0 s (loops)
{ const a = len(1.0); thump(a, 0.02, 45, 1.0, 14); thump(a, 0.30, 55, 0.7, 16); write("heartbeat.wav", fades(a, 0, 100), -6); }
// blood-flow: soft rushing whoosh, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 3141), t => 300 + 200 * Math.sin(2 * Math.PI * t / 1.0), 0.8, "low");
  for (let i = 0; i < a.length; i++) a[i] = n[i] * (0.7 + 0.3 * Math.sin(2 * Math.PI * (i / SR) / 1.0));
  write("blood-flow.wav", fades(a, 300, 300), -16); }
// plastic-pop: the cover unclipping (two clicks + hollow knock), 0.5 s
{ const a = len(0.5); add(a, svf(noise(SR * 0.004, 3151), 2600, 0.4), 1.0); add(a, svf(noise(SR * 0.004, 3152), 2100, 0.4), 0.8, 0.07);
  modal(a, 0.07, 520, [[1, 1, 1], [2.1, 0.4, 1.6]], 0.4, 30); write("plastic-pop.wav", fades(a, 0, 80), -4); }
// screw-clink: three small screws bouncing on a hard table, 1.2 s
{ const a = len(1.2), r = rng(3161);
  [0, 0.18, 0.31, 0.42, 0.5, 0.56, 0.61, 0.66].forEach((t, k) => modal(a, t + 0.02 * r(), 3200 + 900 * Math.abs(r()), METAL, 0.5 * Math.pow(0.8, k), 40));
  write("screw-clink.wav", fades(a, 0, 150), -5); }
// fizz: the reaction at the electrode (tiny bubbles + sparkle), 1.2 s
{ const a = len(1.2); blips(a, 40, 0.0, 1.0, 1800, 4200, 0.18, 3171, 60); add(a, svf(noise(a.length, 3172), 6000, 0.6), 0.12);
  write("fizz.wav", fades(a, 20, 250), -9); }
// zap-hum: electrons flowing (electric buzz), 2 s (loops)
{ const a = len(2), n = svf(noise(a.length, 3181), 2400, 0.5); let ph = 0;
  for (let i = 0; i < a.length; i++) { ph += 2 * Math.PI * 120 / SR; a[i] = 0.35 * Math.sign(Math.sin(ph)) * 0.3 + 0.2 * Math.sin(3 * ph) + 0.15 * n[i]; }
  write("zap-hum.wav", fades(a, 150, 150), -16); }
// current-rise: rising tone as the current climbs, 2.4 s
{ const a = len(2.4); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; ph += 2 * Math.PI * (180 + 520 * t * t / 5.76) / SR; a[i] = (0.5 * Math.sin(ph) + 0.2 * Math.sin(2 * ph)) * Math.min(1, t * 3); }
  write("current-rise.wav", fades(a, 50, 120), -10); }
// water-blip: water molecules forming (two soft droplet blips), 0.6 s
{ const a = len(0.6); blips(a, 2, 0.0, 0.2, 700, 1100, 0.6, 3191, 22); write("water-blip.wav", fades(a, 0, 100), -8); }
// alarm-beep: generic piezo alarm, 4 quick beeps (about 3.1 kHz), 1.4 s
{ const a = len(1.4);
  for (let k = 0; k < 4; k++) { const i0 = Math.round(SR * 0.2 * k), n = Math.round(SR * 0.1);
    for (let i = 0; i < n; i++) { const t = i / SR; a[i0 + i] += Math.sin(2 * Math.PI * 3100 * t) * 0.8 * Math.min(1, i / 200, (n - i) / 200); } }
  write("alarm-beep.wav", a, -6); }
// flip-clack: the alarm turned over on the table, 0.5 s
{ const a = len(0.5); thump(a, 0.0, 160, 0.6, 30); add(a, svf(noise(SR * 0.006, 3201), 1800, 0.5), 0.7); write("flip-clack.wav", fades(a, 0, 80), -5); }
