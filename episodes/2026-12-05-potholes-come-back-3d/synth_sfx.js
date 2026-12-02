// Procedural road / pothole foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, room-tone, wind-outside, rain-heavy, thunder, water-trickle, gravel-pour, splash. New: car-pass, truck-pass, tire-thud, ice-creak, squirt-squelch, asphalt-crack, chunk-fall, shovel-scrape, saw-cut, seal-hiss, street-ambience.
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
// gurgle-ish bubbles: n short rising blips scattered over dur
function blips(a, n, t0, t1, f0, f1, amp, seed, decay = 28) {
  const r = rng(seed);
  for (let k = 0; k < n; k++) { const ts = t0 + (t1 - t0) * Math.abs(r()), f = f0 + (f1 - f0) * Math.abs(r()), i0 = Math.round(ts * SR);
    for (let i = i0; i < a.length && i < i0 + SR * 0.12; i++) { const t = (i - i0) / SR; a[i] += amp * Math.sin(2 * Math.PI * f * (1 + 2.2 * t) * t) * Math.exp(-t * decay); } }
}
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// room-tone: quiet hallway (low air + faint hum), 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 9051), 300, 0.4, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] + 0.05 * Math.sin(2 * Math.PI * 120 * t); }
  write("room-tone.wav", fades(a, 300, 300), -20); }
const GLASS = [[1, 1, 1], [2.32, 0.6, 1.4], [4.25, 0.35, 2.0], [6.8, 0.2, 2.8]];
// wind-outside: winter wind (slow swelling band noise), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 591), t => 500 + 250 * Math.sin(2 * Math.PI * 0.4 * t), 0.9);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * 0.33 * t)); }
  write("wind-outside.wav", fades(a, 300, 300), -16); }
// rain-heavy: storm rain on a lawn and siding, 2.0 s (loops)
{ const a = len(2.0); add(a, svf(noise(a.length, 911), 3200, 0.8), 0.35); add(a, svf(noise(a.length, 912), 700, 0.7), 0.25);
  const r = rng(913); for (let k = 0; k < 220; k++) add(a, svf(noise(SR * 0.004, 914 + k), 2500 + 3000 * Math.abs(r()), 0.5), 0.25, 1.95 * Math.abs(r()));
  write("rain-heavy.wav", fades(a, 100, 100), -12); }
// thunder: crack + long low rumble, 3 s
{ const a = len(3); add(a, svf(noise(SR * 0.08, 921), 2500, 0.5), 0.8, 0); const lo = svf(noise(a.length, 922), t => 70 + 40 * Math.exp(-t), 0.5, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 1.4 * lo[i] * Math.min(1, t / 0.05) * Math.exp(-t * 1.1); }
  write("thunder.wav", fades(a, 0, 300), -3); }
// water-trickle: water seeping through the seam, 2.0 s
{ const a = len(2.0); add(a, svf(noise(a.length, 841), 1800, 0.9), 0.08); blips(a, 45, 0, 1.9, 600, 1400, 0.3, 842, 40);
  write("water-trickle.wav", fades(a, 100, 250), -13); }
// gravel-pour: pebbles landing around the pipe, 1.2 s
{ const a = len(1.2); const r = rng(951); for (let k = 0; k < 120; k++) { const t0 = 1.1 * Math.pow(Math.abs(r()), 0.7); add(a, svf(noise(SR * 0.005, 952 + k), 1800 + 2500 * Math.abs(r()), 0.5), 0.5, t0); }
  write("gravel-pour.wav", fades(a, 10, 200), -8); }
// splash: water pouring out onto the lawn, 2.0 s
{ const a = len(2.0); add(a, svf(noise(a.length, 991), 1300, 0.7), 0.35); blips(a, 60, 0, 1.9, 400, 1100, 0.2, 992, 35);
  write("splash.wav", fades(a, 80, 300), -11); }
// car-pass: tyre roar + engine swell passing by, 2.6 s
{ const a = len(2.6), n = svf(noise(a.length, 1101), t => 500 + 300 * Math.sin(Math.PI * t / 2.6), 0.7), lo = svf(noise(a.length, 1102), 140, 0.6, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR, env = Math.exp(-Math.pow((t - 1.3) / 0.55, 2)); a[i] = (0.6 * n[i] + 0.8 * lo[i]) * env; }
  write("car-pass.wav", fades(a, 50, 200), -8); }
// truck-pass: heavier, lower, longer, 3 s
{ const a = len(3.0), n = svf(noise(a.length, 1111), 320, 0.6), lo = svf(noise(a.length, 1112), 80, 0.5, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR, env = Math.exp(-Math.pow((t - 1.5) / 0.75, 2)); a[i] = (0.5 * n[i] + 1.1 * lo[i] + 0.15 * Math.sin(2 * Math.PI * 55 * t)) * env; }
  write("truck-pass.wav", fades(a, 50, 200), -6); }
// tire-thud: wheel drops into / hits the soft spot, 0.6 s
{ const a = len(0.6); thump(a, 0, 60, 1.0, 9); add(a, svf(noise(SR * 0.05, 1121), 400, 0.6), 0.5, 0); write("tire-thud.wav", fades(a, 0, 100), -4); }
// ice-creak: freezing / expanding ice (creaky crackle), 1.2 s
{ const a = len(1.2); const r = rng(1131); for (let k = 0; k < 40; k++) modal(a, 1.1 * Math.abs(r()), 900 + 1600 * Math.abs(r()), [[1, 1, 1], [2.4, 0.4, 2]], 0.15, 70);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 0.12 * Math.sin(2 * Math.PI * (180 + 60 * t) * t) * Math.sin(Math.PI * t / 1.2); }
  write("ice-creak.wav", fades(a, 30, 200), -9); }
// squirt-squelch: water + mud forced up a crack, 0.7 s
{ const a = len(0.7); add(a, svf(noise(a.length, 1141), t => 300 + 1800 * t, 0.7), 0.5); blips(a, 18, 0.05, 0.5, 250, 700, 0.4, 1142, 25);
  write("squirt-squelch.wav", fades(a, 10, 150), -7); }
// asphalt-crack: pavement breaking, 0.7 s
{ const a = len(0.7); for (const t0 of [0, 0.06, 0.15, 0.27]) add(a, svf(noise(SR * 0.015, 1151 + t0 * 1000), 1800, 0.4), 0.9, t0);
  thump(a, 0.02, 75, 0.6, 14); write("asphalt-crack.wav", fades(a, 0, 120), -4); }
// chunk-fall: asphalt chunks dropping into the hole, 0.9 s
{ const a = len(0.9); for (const [t0, f] of [[0, 140], [0.12, 180], [0.25, 120], [0.4, 160]]) { thump(a, t0, f, 0.6, 24); add(a, svf(noise(SR * 0.03, 1161 + f), 900, 0.6), 0.4, t0); }
  write("chunk-fall.wav", fades(a, 0, 120), -6); }
// shovel-scrape: shovel of cold patch tipped in, 1.0 s
{ const a = len(1.0); add(a, svf(noise(a.length, 1171), 2200, 0.5), 0.3); const r = rng(1172);
  for (let k = 0; k < 60; k++) add(a, svf(noise(SR * 0.006, 1173 + k), 900 + 1500 * Math.abs(r()), 0.5), 0.5, 0.3 + 0.6 * Math.abs(r()));
  write("shovel-scrape.wav", fades(a, 20, 200), -8); }
// saw-cut: concrete saw biting the asphalt, 1.4 s
{ const a = len(1.4); let ph = 0; for (let i = 0; i < a.length; i++) { const t = i / SR; ph += 2 * Math.PI * 1100 / SR; a[i] = 0.25 * Math.sin(ph) + 0.15 * Math.sin(3 * ph) * Math.min(1, t / 0.1); }
  add(a, svf(noise(a.length, 1181), 3000, 0.6), 0.35); write("saw-cut.wav", fades(a, 50, 250), -10); }
// seal-hiss: sealant poured on hot seams, 1.0 s
{ const a = len(1.0); add(a, svf(noise(a.length, 1191), 5000, 0.8), 0.5); write("seal-hiss.wav", fades(a, 60, 300), -14); }
// street-ambience: distant traffic + birds-free evening air, 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 1201), 250, 0.5, "low"), mid = svf(noise(a.length, 1202), 900, 0.9);
  for (let i = 0; i < a.length; i++) a[i] = lo[i] + 0.2 * mid[i];
  write("street-ambience.wav", fades(a, 300, 300), -20); }
