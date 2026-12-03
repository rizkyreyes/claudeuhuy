// Procedural sewer-roots foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: water-rush, drip, deny-thud. New: soil-creak (root growth), clay-crack, gurgle, sewage-rise, cutter-whir, root-snap, liner-slide, pvc-clunk, yard-tone.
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
// water-rush: wastewater running in the lateral, 2.5 s (loops)
{ const a = len(2.5), n = svf(noise(a.length, 7111), 900, 0.6), lo = svf(noise(a.length, 7112), 240, 0.5, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (0.6 * n[i] + 0.7 * lo[i]) * (0.85 + 0.15 * Math.sin(2 * Math.PI * 4.3 * t)); }
  write("water-rush.wav", fades(a, 200, 200), -12); }
// soil-creak: a root pushing through soil (slow fibrous creak), 1.6 s
{ const a = len(1.6), r = rng(5101);
  for (let k = 0; k < 50; k++) { const ts = 0.05 + 1.45 * k / 50 + 0.005 * r(); modal(a, ts, 240 + 60 * Math.sin(k / 6), [[1, 1, 1], [2.2, 0.4, 1.5]], 0.09, 70); }
  add(a, svf(noise(a.length, 5102), 600, 0.6), 0.15); write("soil-creak.wav", fades(a, 60, 200), -10); }
// clay-crack: a clay joint cracking / shifting (dry crack + ceramic ring), 0.8 s
{ const a = len(0.8); add(a, svf(noise(SR * 0.01, 5111), 3200, 0.4), 1.0); add(a, svf(noise(SR * 0.006, 5112), 2200, 0.4), 0.6, 0.04);
  modal(a, 0.004, 1450, [[1, 1, 1], [2.5, 0.45, 1.5], [4.1, 0.2, 2.2]], 0.3, 18); thump(a, 0.01, 70, 0.5, 12); write("clay-crack.wav", fades(a, 0, 150), -4); }
// gurgle: water backing up in a pipe (bubbly low gurgle), 1.8 s
{ const a = len(1.8), lo = svf(noise(a.length, 5121), 180, 0.5, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.5 * lo[i];
  blips(a, 30, 0.05, 1.7, 160, 420, 0.32, 5122, 22); write("gurgle.wav", fades(a, 40, 250), -6); }
// sewage-rise: water welling up out of a floor drain (rising swell + slosh), 2.4 s
{ const a = len(2.4), n = svf(noise(a.length, 5131), t => 250 + 300 * t / 2.4, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t / 1.6) * (0.8 + 0.2 * Math.sin(2 * Math.PI * 2.1 * t)); }
  blips(a, 14, 0.8, 2.2, 200, 380, 0.25, 5132, 20); write("sewage-rise.wav", fades(a, 50, 300), -6); }
// cutter-whir: a cable root cutter spinning in the pipe (motor whine + scraping), 1.6 s
{ const a = len(1.6), r = rng(5141), n = svf(noise(a.length, 5142), 2200, 0.5); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; ph += 2 * Math.PI * (180 + 40 * Math.min(1, t / 0.3)) / SR; a[i] = 0.35 * Math.sin(ph) + 0.2 * Math.sin(3 * ph) + n[i] * (Math.abs(r()) > 0.85 ? 0.7 : 0.15); }
  write("cutter-whir.wav", fades(a, 60, 200), -8); }
// root-snap: roots being cut (fibrous snaps), 0.9 s
{ const a = len(0.9), r = rng(5151); for (let k = 0; k < 9; k++) { const ts = 0.7 * Math.abs(r()); add(a, svf(noise(SR * 0.008, 5152 + k), 1800 + 1200 * Math.abs(r()), 0.5), 0.7, ts); thump(a, ts, 150, 0.15, 40); }
  write("root-snap.wav", fades(a, 0, 150), -6); }
// liner-slide: a liner sliding through the pipe (long soft scrape), 2.2 s
{ const a = len(2.2), n = svf(noise(a.length, 5161), t => 900 + 300 * Math.sin(2 * Math.PI * t / 2.2), 0.6);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 2.2); }
  write("liner-slide.wav", fades(a, 40, 200), -10); }
// pvc-clunk: a new plastic pipe section set in place (hollow plastic knock), 0.5 s
{ const a = len(0.5); thump(a, 0, 180, 0.6, 30); modal(a, 0.003, 760, [[1, 1, 1], [2.3, 0.4, 1.7]], 0.3, 30); add(a, svf(noise(SR * 0.01, 5171), 1600, 0.5), 0.4);
  write("pvc-clunk.wav", fades(a, 0, 100), -6); }
// drip: one drop landing, 0.3 s
{ const a = len(0.3); blips(a, 1, 0.0, 0.001, 900, 900, 0.8, 8181, 40); add(a, svf(noise(SR * 0.002, 8182), 2500, 0.5), 0.3); write("drip.wav", fades(a, 0, 80), -10); }
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// yard-tone: quiet yard (soft air + far birds), 3 s (loops)
{ const a = len(3), w = svf(noise(a.length, 5181), 450, 0.7);
  for (let i = 0; i < a.length; i++) a[i] = 0.8 * w[i];
  for (const [t0, f] of [[0.6, 3100], [0.75, 3300], [2.1, 2900]]) { const i0 = Math.round(t0 * SR); for (let i = i0; i < i0 + SR * 0.12; i++) { const t = (i - i0) / SR; a[i] += 0.05 * Math.sin(2 * Math.PI * (f + 900 * t) * t) * Math.sin(Math.PI * t / 0.12); } }
  write("yard-tone.wav", fades(a, 300, 300), -20); }
