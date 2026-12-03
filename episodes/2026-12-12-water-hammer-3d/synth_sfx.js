// Procedural water-hammer foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, drip. New: pipe-bang, water-rush, solenoid-clack, pressure-swell, fitting-strain, screw-fall, bubble-pops, piston-thump, laundry-tone.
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
// gurgle-ish bubbles: n short rising blips scattered over dur
function blips(a, n, t0, t1, f0, f1, amp, seed, decay = 28) {
  const r = rng(seed);
  for (let k = 0; k < n; k++) { const ts = t0 + (t1 - t0) * Math.abs(r()), f = f0 + (f1 - f0) * Math.abs(r()), i0 = Math.round(ts * SR);
    for (let i = i0; i < a.length && i < i0 + SR * 0.12; i++) { const t = (i - i0) / SR; a[i] += amp * Math.sin(2 * Math.PI * f * (1 + 2.2 * t) * t) * Math.exp(-t * decay); } }
}
// pipe-bang: copper pipe slamming into a wood stud (hollow knock + metal ring + low thud), 0.9 s
{ const a = len(0.9); thump(a, 0, 85, 1, 10); modal(a, 0.002, 760, [[1, 1, 1], [2.76, 0.55, 1.4], [5.4, 0.3, 2.2], [8.9, 0.15, 3]], 0.45, 7);
  modal(a, 0.002, 210, [[1, 1, 1], [2.3, 0.4, 1.6]], 0.35, 18); add(a, svf(noise(SR * 0.015, 7101), 1400, 0.5), 0.8);
  write("pipe-bang.wav", fades(a, 0, 200), -3); }
// water-rush: water running through the line (band noise + low body), 2.5 s (loops)
{ const a = len(2.5), n = svf(noise(a.length, 7111), 900, 0.6), lo = svf(noise(a.length, 7112), 240, 0.5, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (0.6 * n[i] + 0.7 * lo[i]) * (0.85 + 0.15 * Math.sin(2 * Math.PI * 4.3 * t)); }
  write("water-rush.wav", fades(a, 200, 200), -12); }
// solenoid-clack: washer inlet valve snapping shut (sharp click + small body), 0.4 s
{ const a = len(0.4); add(a, svf(noise(SR * 0.003, 7121), 3400, 0.4), 1.0); modal(a, 0.001, 1850, [[1, 1, 1], [2.4, 0.5, 1.5]], 0.4, 45); thump(a, 0, 160, 0.5, 35);
  write("solenoid-clack.wav", fades(a, 0, 80), -5); }
// pressure-swell: the column piling up against the valve (low rising rumble), 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 7131), t => 80 + 260 * t / 1.6, 0.6, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.pow(t / 1.6, 1.5) + 0.3 * Math.sin(2 * Math.PI * (45 + 40 * t) * t) * (t / 1.6); }
  write("pressure-swell.wav", fades(a, 50, 60), -6); }
// fitting-strain: a joint flexing under the surge (short metallic groan), 0.6 s
{ const a = len(0.6), r = rng(7141);
  for (let k = 0; k < 26; k++) modal(a, 0.02 + 0.5 * k / 26 + 0.003 * r(), 520 + 90 * Math.sin(k / 4), [[1, 1, 1], [2.7, 0.4, 1.5]], 0.10, 55);
  write("fitting-strain.wav", fades(a, 20, 150), -9); }
// screw-fall: a loose screw dropping onto the plate (three small tinks), 0.7 s
{ const a = len(0.7); [[0, 0.7], [0.16, 0.45], [0.27, 0.25]].forEach(([t, g]) => { modal(a, t, 3100, METAL, g, 30); add(a, svf(noise(SR * 0.002, 7151), 5000, 0.5), 0.3 * g, t); });
  write("screw-fall.wav", fades(a, 0, 120), -10); }
// bubble-pops: air dissolving into the water (soft rising blips), 1.4 s
{ const a = len(1.4); blips(a, 14, 0.05, 1.25, 500, 1100, 0.35, 7161, 40); write("bubble-pops.wav", fades(a, 10, 150), -12); }
// piston-thump: the arrestor piston taking the surge (soft damped thud + air sigh), 0.8 s
{ const a = len(0.8), h = svf(noise(a.length, 7171), 1200, 0.8); thump(a, 0, 70, 0.8, 16);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 0.25 * h[i] * Math.exp(-t * 6) * Math.min(1, t / 0.05); }
  write("piston-thump.wav", fades(a, 0, 200), -7); }
// drip: one drop landing (short rising blip), 0.3 s
{ const a = len(0.3); blips(a, 1, 0.0, 0.001, 900, 900, 0.8, 8181, 40); add(a, svf(noise(SR * 0.002, 8182), 2500, 0.5), 0.3); write("drip.wav", fades(a, 0, 80), -10); }
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// laundry-tone: quiet laundry room (low air + faint 60 Hz appliance hum), 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 7181), 280, 0.4, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] + 0.05 * Math.sin(2 * Math.PI * 60 * t) + 0.02 * Math.sin(2 * Math.PI * 120 * t); }
  write("laundry-tone.wav", fades(a, 300, 300), -20); }
