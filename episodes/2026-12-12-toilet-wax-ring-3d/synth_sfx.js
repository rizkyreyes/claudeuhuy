// Procedural toilet / wax ring / floor foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, room-tone. New: ceramic-thunk, wax-squish, ceramic-clack, flange-clunk, screw-zip, bolt-tink, ratchet, water-flush, drip,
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
// ceramic-thunk: the toilet landing on the floor/ring (heavy porcelain body + short ring), 0.7 s
{ const a = len(0.7); thump(a, 0, 70, 1, 12); modal(a, 0.004, 1150, [[1, 1, 1], [2.6, 0.45, 1.5], [4.3, 0.2, 2.2]], 0.28, 16);
  add(a, svf(noise(SR * 0.02, 8101), 900, 0.5), 0.5); write("ceramic-thunk.wav", fades(a, 0, 150), -4); }
// wax-squish: wax pressed flat (low wet squeeze), 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 8111), t => 420 - 260 * t, 0.35);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * Math.min(1, t / 0.75)) * (0.7 + 0.3 * Math.sin(2 * Math.PI * 9 * t)); }
  thump(a, 0.02, 90, 0.3, 14); write("wax-squish.wav", fades(a, 10, 150), -8); }
// ceramic-clack: the toilet rocking onto one base edge (short hard tap), 0.35 s
{ const a = len(0.35); add(a, svf(noise(SR * 0.004, 8121), 2600, 0.5), 0.9); modal(a, 0.002, 1700, [[1, 1, 1], [2.5, 0.4, 1.6]], 0.35, 40); thump(a, 0, 110, 0.4, 40);
  write("ceramic-clack.wav", fades(a, 0, 80), -6); }
// flange-clunk: plastic flange dropping onto the floor, 0.45 s
{ const a = len(0.45); thump(a, 0, 140, 0.7, 30); modal(a, 0.003, 620, [[1, 1, 1], [2.2, 0.35, 1.8]], 0.25, 35);
  add(a, svf(noise(SR * 0.01, 8131), 1500, 0.5), 0.5); write("flange-clunk.wav", fades(a, 0, 100), -6); }
// screw-zip: a screw driven into plywood (drill whine + wood crunch), 0.6 s
{ const a = len(0.6), r = rng(8141), n = svf(noise(a.length, 8142), 1800, 0.4); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; ph += 2 * Math.PI * (520 + 140 * t) / SR; a[i] = 0.25 * Math.sign(Math.sin(ph)) * 0.5 + n[i] * (Math.abs(r()) > 0.8 ? 0.8 : 0.15); }
  write("screw-zip.wav", fades(a, 20, 120), -10); }
// bolt-tink: brass bolt standing up (small metallic tink), 0.5 s
{ const a = len(0.5); modal(a, 0, 2400, METAL, 0.6, 12); add(a, svf(noise(SR * 0.003, 8151), 4000, 0.5), 0.4); write("bolt-tink.wav", fades(a, 0, 150), -9); }
// ratchet: nut snugged down (fast dry clicks), 0.7 s
{ const a = len(0.7); for (let k = 0; k < 9; k++) { add(a, svf(noise(SR * 0.003, 8161 + k), 3000, 0.45), 0.8 * (1 - k / 12), 0.06 * k); modal(a, 0.06 * k, 2100, [[1, 1, 1]], 0.12, 90); }
  write("ratchet.wav", fades(a, 0, 100), -8); }
// water-flush: water rushing down the horn and drain (filtered noise swell + gurgle), 2.6 s
{ const a = len(2.6), n = svf(noise(a.length, 8171), t => 700 + 500 * Math.sin(Math.PI * t / 2.6), 0.5), lo = svf(noise(a.length, 8172), 260, 0.5, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR, env = Math.min(1, t / 0.25) * Math.exp(-Math.max(0, t - 0.8) * 1.2); a[i] = env * (0.7 * n[i] + 0.6 * lo[i]); }
  blips(a, 26, 0.4, 2.4, 220, 520, 0.18, 8173); write("water-flush.wav", fades(a, 30, 300), -6); }
// drip: one drop landing (short rising blip), 0.3 s
{ const a = len(0.3); blips(a, 1, 0.0, 0.001, 900, 900, 0.8, 8181, 40); add(a, svf(noise(SR * 0.002, 8182), 2500, 0.5), 0.3); write("drip.wav", fades(a, 0, 80), -10); }
// gas-hiss: sewer gas pushing up (airy hiss), 1.6 s
{ const a = len(1.6), h = svf(noise(a.length, 8191), 3200, 0.7);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = h[i] * Math.sin(Math.PI * t / 1.6) * (0.8 + 0.2 * Math.sin(2 * Math.PI * 3 * t)); }
  write("gas-hiss.wav", fades(a, 60, 300), -14); }
// crack-stinger: porcelain / seal cracking (sharp crack + low thud), 0.7 s
{ const a = len(0.7); add(a, svf(noise(SR * 0.012, 8201), 3800, 0.4), 1.0); add(a, svf(noise(SR * 0.008, 8202), 2600, 0.4), 0.7, 0.03);
  thump(a, 0.01, 55, 0.7, 9); modal(a, 0.005, 2900, [[1, 1, 1], [2.3, 0.4, 1.5]], 0.2, 22); write("crack-stinger.wav", fades(a, 0, 150), -4); }
// wood-creak: soft floor giving (slow stick-slip creak), 0.9 s
{ const a = len(0.9), r = rng(8211);
  for (let k = 0; k < 40; k++) { const ts = 0.05 + 0.75 * k / 40 + 0.004 * r(); modal(a, ts, 380 + 60 * Math.sin(k / 5), [[1, 1, 1], [2.1, 0.5, 1.4]], 0.12, 60); }
  write("wood-creak.wav", fades(a, 30, 150), -10); }
// crumble: rotten wood chunks breaking off and landing (soft crumbles + taps), 1.2 s
{ const a = len(1.2), r = rng(8221); for (let k = 0; k < 18; k++) { const ts = 1.0 * Math.abs(r()); add(a, svf(noise(SR * 0.02, 8222 + k), 700 + 500 * Math.abs(r()), 0.5), 0.5, ts); thump(a, ts, 120 + 60 * Math.abs(r()), 0.15, 40); }
  write("crumble.wav", fades(a, 0, 200), -8); }
// plastic-slide: a shim pushed in under the base (short scrape), 0.5 s
{ const a = len(0.5), n = svf(noise(a.length, 8231), t => 1400 + 1600 * t, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 0.5); }
  modal(a, 0.42, 1500, [[1, 1, 1]], 0.2, 50); write("plastic-slide.wav", fades(a, 10, 80), -10); }
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// room-tone: quiet bathroom (low air + faint fan), 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 9051), 300, 0.4, "low"), fan = svf(noise(a.length, 9052), 900, 0.8);
  for (let i = 0; i < a.length; i++) a[i] = lo[i] + 0.25 * fan[i];
  write("room-tone.wav", fades(a, 300, 300), -20); }
