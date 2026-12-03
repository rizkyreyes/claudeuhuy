// Procedural frost-free-spigot foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, room-tone, wind-outside, water-trickle, splash. New: valve-squeak, ice-creak, pipe-crack, drip-plink, hose-thud, screw-rattle, spray-hiss.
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
// water-trickle: water seeping through the seam, 2.0 s
{ const a = len(2.0); add(a, svf(noise(a.length, 841), 1800, 0.9), 0.08); blips(a, 45, 0, 1.9, 600, 1400, 0.3, 842, 40);
  write("water-trickle.wav", fades(a, 100, 250), -13); }
// splash: water pouring out onto the lawn, 2.0 s
{ const a = len(2.0); add(a, svf(noise(a.length, 991), 1300, 0.7), 0.35); blips(a, 60, 0, 1.9, 400, 1100, 0.2, 992, 35);
  write("splash.wav", fades(a, 80, 300), -11); }
// valve-squeak: handle + stem turning in the packing, 1.0 s
{ const a = len(1.0), r = rng(6101);
  for (let k = 0; k < 9; k++) { const t0 = 0.05 + k * 0.1 + 0.02 * r(), f = 900 + 250 * Math.sin(k);
    for (let i = Math.round(t0 * SR); i < a.length && i < Math.round((t0 + 0.07) * SR); i++) { const t = i / SR - t0; a[i] += 0.5 * Math.sin(2 * Math.PI * f * (1 + 0.6 * t) * t) * Math.sin(Math.PI * t / 0.07); } }
  add(a, svf(noise(a.length, 6102), 2600, 0.8), 0.08); write("valve-squeak.wav", fades(a, 20, 120), -10); }
// ice-creak: water freezing, slow creaks + crackles, 1.5 s
{ const a = len(1.5), r = rng(6111); add(a, svf(noise(a.length, 6112), t => 300 + 500 * t, 2.5), 0.25);
  for (let k = 0; k < 40; k++) add(a, svf(noise(SR * 0.004, 6113 + k), 2000 + 3000 * Math.abs(r()), 0.5), 0.5, 1.45 * Math.abs(r()));
  write("ice-creak.wav", fades(a, 80, 200), -9); }
// pipe-crack: brass / copper splitting, 0.8 s
{ const a = len(0.8); add(a, svf(noise(SR * 0.03, 6121), 3500, 0.4), 1.0); modal(a, 0.005, 1450, METAL, 0.45, 14); thump(a, 0, 90, 0.5, 18);
  write("pipe-crack.wav", fades(a, 0, 150), -4); }
// drip-plink: drops falling out of the spout, 1.5 s
{ const a = len(1.5); blips(a, 7, 0, 1.4, 900, 1500, 0.6, 6131, 45); write("drip-plink.wav", fades(a, 5, 100), -9); }
// hose-thud: hose end dropping into the snow, 0.6 s
{ const a = len(0.6); thump(a, 0, 75, 0.9, 14); add(a, svf(noise(SR * 0.08, 6141), 600, 0.6), 0.5); write("hose-thud.wav", fades(a, 0, 100), -5); }
// screw-rattle: coupling threads turning on, 0.8 s
{ const a = len(0.8), r = rng(6151); for (let k = 0; k < 14; k++) modal(a, 0.04 + k * 0.05 + 0.01 * r(), 2400 + 300 * r(), [[1, 1, 1], [2.3, 0.4, 1.8]], 0.25, 60);
  write("screw-rattle.wav", fades(a, 5, 100), -9); }
// spray-hiss: water spraying out of the split under pressure, 2 s (loops)
{ const a = len(2.0); add(a, svf(noise(a.length, 6161), 3200, 0.6), 0.6); blips(a, 50, 0, 1.9, 700, 1600, 0.15, 6162, 40);
  write("spray-hiss.wav", fades(a, 60, 200), -10); }
