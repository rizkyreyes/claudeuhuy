// Procedural surge-protector foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, studio-hum, room-tone. New: thunder, elec-zap, mov-crackle, sparks, motor-start, lid-pop, click-off, power-buzz, mains-hum.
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
// thunder: close lightning crack + rolling rumble, 2.6 s
{ const a = len(2.6); add(a, svf(noise(SR * 0.08, 9501), 3500, 0.3), 1.0); thump(a, 0.02, 45, 0.9, 2.2);
  const rb = svf(noise(a.length, 9502), t => 180 - 50 * t, 0.5, "low"); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 1.4 * rb[i] * Math.exp(-t * 1.1) * (0.6 + 0.4 * Math.sin(2 * Math.PI * 2.3 * t)); }
  write("thunder.wav", fades(a, 0, 500), -3); }
// elec-zap: an electric arc snap with a falling buzz, 0.5 s
{ const a = len(0.5), n = noise(a.length, 9511); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (120 + 900 * Math.exp(-t * 12)) / SR; a[i] = (0.6 * Math.sign(Math.sin(p)) + 0.5 * n[i] * Math.exp(-t * 30)) * Math.exp(-t * 7); }
  write("elec-zap.wav", fades(a, 2, 80), -6); }
// mov-crackle: the disc conducting (dense crackle + hiss), 1.2 s
{ const a = len(1.2); blips(a, 120, 0, 1.1, 2000, 6000, 0.2, 9521, 150); add(a, svf(noise(a.length, 9522), 5000, 0.3), 0.15); write("mov-crackle.wav", fades(a, 20, 200), -12); }
// sparks: a burst of spark ticks, 1.0 s
{ const a = len(1.0); blips(a, 70, 0, 0.8, 2500, 7000, 0.35, 9531, 220); add(a, svf(noise(SR * 0.05, 9532), 4000, 0.3), 0.6); write("sparks.wav", fades(a, 0, 200), -9); }
// motor-start: a compressor/fan motor kicking on (thump + rising hum), 1.5 s
{ const a = len(1.5); let p = 0; thump(a, 0, 60, 0.7, 6);
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (30 + 30 * Math.min(1, t / 0.6)) / SR; a[i] += (0.5 * Math.sin(p) + 0.25 * Math.sin(2 * p)) * Math.min(1, t / 0.3); }
  add(a, svf(noise(a.length, 9541), 700, 0.5), 0.2); write("motor-start.wav", fades(a, 5, 250), -8); }
// lid-pop: a plastic housing lid popping off, 0.35 s
{ const a = len(0.35); add(a, svf(noise(SR * 0.01, 9551), 1800, 0.4), 1.0); modal(a, 0.002, 900, [[1, 1, 1], [2.1, 0.4, 1.8]], 0.4, 50); write("lid-pop.wav", fades(a, 0, 60), -7); }
// click-off: a small LED/switch click, 0.2 s
{ const a = len(0.2); add(a, svf(noise(SR * 0.003, 9561), 5000, 0.3), 1.0); modal(a, 0.001, 2600, METAL, 0.25, 90); write("click-off.wav", fades(a, 0, 40), -8); }
// power-buzz: a harsh 120 Hz buzz for an unprotected spike, 1.0 s
{ const a = len(1.0); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * 120 / SR; a[i] = (Math.sign(Math.sin(p)) * 0.5 + Math.sin(3 * p) * 0.3) * Math.min(1, t / 0.05) * (0.8 + 0.2 * Math.sin(2 * Math.PI * 9 * t)); }
  write("power-buzz.wav", fades(a, 5, 200), -12); }
// mains-hum: quiet 60 Hz electrical hum bed for the cutaways, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 9571), 300, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; a[i] = 0.4 * Math.sin(p) + 0.2 * Math.sin(2 * p) + 0.08 * Math.sin(3 * p) + 0.5 * n[i]; } write("mains-hum.wav", fades(a, 300, 300), -22); }
