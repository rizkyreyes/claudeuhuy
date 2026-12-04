// Procedural double-pane window foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, gas-hiss. New: room-hush, studio-hum, glass-squeak, seal-crack, bead-pour, metal-tink, rubber-press, sun-swell, glass-creak, night-wind, air-seep, drip-condense, glass-slide, glass-thud.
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
// room-hush: quiet living room in winter (soft low air + faint radiator tick), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8101), 500, 0.7, "low"), h = svf(noise(a.length, 8102), 3000, 0.6);
  for (let i = 0; i < a.length; i++) a[i] = 0.8 * n[i] + 0.06 * h[i];
  modal(a, 1.7, 2400, [[1, 1, 1]], 0.02, 90); write("room-hush.wav", fades(a, 400, 400), -27); }
// studio-hum: dark studio bed for the macro (low hum + air), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8111), 260, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 55 / SR; a[i] = 0.7 * n[i] + 0.08 * Math.sin(p) + 0.04 * Math.sin(3 * p); }
  write("studio-hum.wav", fades(a, 400, 400), -26); }
// gas-hiss: gas seeping out through a crack, 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 7151), 5200, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * Math.min(1, t / 1.6)); }
  write("gas-hiss.wav", fades(a, 50, 200), -16); }
// glass-squeak: a cloth rubbing glass (4 strokes of rubbery squeaks), 2.6 s
{ const a = len(2.6);
  for (let k = 0; k < 4; k++) { const t0 = 0.05 + k * 0.55, i0 = Math.round(t0 * SR), n = svf(noise(SR * 0.45, 8121 + k), 1800, 0.25);
    let ph = 0; for (let i = 0; i < n.length && i0 + i < a.length; i++) { const t = i / SR, env = Math.sin(Math.PI * t / 0.45);
      ph += 2 * Math.PI * (900 + 500 * Math.sin(2 * Math.PI * t * 7) + k * 60) / SR; a[i0 + i] += env * (0.5 * n[i] + 0.12 * Math.sin(ph) * (0.5 + 0.5 * Math.sin(2 * Math.PI * t * 31))); } }
  write("glass-squeak.wav", fades(a, 10, 150), -8); }
// seal-crack: the seal splitting (sharp crackle + low thud), 0.7 s
{ const a = len(0.7), r = rng(8131);
  for (let k = 0; k < 9; k++) add(a, svf(noise(SR * 0.004, 8132 + k), 3500 + 2000 * Math.abs(r()), 0.3), 0.5 + 0.5 * Math.abs(r()), 0.01 + 0.12 * Math.abs(r()));
  thump(a, 0.0, 70, 0.6, 14); write("seal-crack.wav", fades(a, 0, 120), -4); }
// bead-pour: tiny beads raining into a metal channel (many clicks, rising then settling), 1.6 s
{ const a = len(1.6), r = rng(8141);
  for (let k = 0; k < 140; k++) { const t0 = 1.4 * Math.pow(Math.abs(r()), 0.8); add(a, svf(noise(SR * 0.003, 8142 + k), 4200 + 2500 * Math.abs(r()), 0.3), 0.25 + 0.4 * Math.abs(r()), t0);
    if (k % 5 === 0) modal(a, t0, 3100 + 1600 * Math.abs(r()), METAL, 0.02, 80); }
  write("bead-pour.wav", fades(a, 0, 200), -6); }
// metal-tink: light aluminium tap, 0.5 s
{ const a = len(0.5); modal(a, 0, 1650, METAL, 0.6, 9); add(a, svf(noise(SR * 0.005, 8151), 5000, 0.3), 0.5); write("metal-tink.wav", fades(a, 0, 80), -6); }
// rubber-press: sticky rubber pressed onto glass (soft squelch + tack), 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 8161), t => 700 - 400 * Math.min(1, t / 0.6), 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * Math.min(1, t / 0.6)) * (t < 0.6 ? 1 : 0); }
  blips(a, 4, 0.45, 0.65, 300, 600, 0.25, 8162, 40); write("rubber-press.wav", fades(a, 10, 120), -6); }
// sun-swell: warm rising swell (sun comes up), 1.5 s
{ const a = len(1.5); let p1 = 0, p2 = 0; const n = svf(noise(a.length, 8171), t => 400 + 1600 * t / 1.5, 0.7);
  for (let i = 0; i < a.length; i++) { const t = i / SR, f = 220 + 110 * t / 1.5; p1 += 2 * Math.PI * f / SR; p2 += 2 * Math.PI * f * 1.5 / SR;
    a[i] = (0.4 * Math.sin(p1) + 0.25 * Math.sin(p2) + 0.3 * n[i]) * Math.pow(t / 1.5, 1.6); }
  write("sun-swell.wav", fades(a, 50, 150), -8); }
// glass-creak: glass flexing under pressure (slow groan with ticks), 1.2 s
{ const a = len(1.2); let p = 0; const n = svf(noise(a.length, 8181), 900, 0.15);
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (140 + 40 * Math.sin(2 * Math.PI * t * 1.3)) / SR;
    a[i] = (0.3 * Math.sin(p) * (0.5 + 0.5 * Math.sin(2 * Math.PI * t * 23)) + 0.4 * n[i]) * Math.sin(Math.PI * t / 1.2); }
  modal(a, 0.35, 2900, METAL, 0.05, 70); modal(a, 0.8, 3300, METAL, 0.04, 70); write("glass-creak.wav", fades(a, 20, 150), -7); }
// night-wind: cold night outside (soft high whistle + low wind), 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8191), t => 380 + 200 * Math.sin(2 * Math.PI * t / 4), 0.5), w = svf(noise(a.length, 8192), 2200, 0.08);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (0.8 * n[i] + 0.12 * w[i]) * (0.6 + 0.4 * Math.sin(2 * Math.PI * t / 4 + 1)); }
  write("night-wind.wav", fades(a, 400, 400), -18); }
// air-seep: humid air sneaking in through a crack (thin breathy seep), 1.6 s
{ const a = len(1.6), n = svf(noise(a.length, 8201), t => 2500 + 800 * Math.sin(2 * Math.PI * t * 0.8), 0.35);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 1.6) * (0.7 + 0.3 * Math.sin(2 * Math.PI * t * 2.2)); }
  write("air-seep.wav", fades(a, 50, 200), -12); }
// drip-condense: droplets forming on glass (tiny wet blips), 1.4 s
{ const a = len(1.4); blips(a, 18, 0.0, 1.3, 900, 2200, 0.35, 8211, 45); write("drip-condense.wav", fades(a, 10, 150), -6); }
// glass-slide: a glass unit sliding out of its frame (soft scrape), 0.9 s
{ const a = len(0.9), n = svf(noise(a.length, 8221), t => 1200 + 600 * t, 0.3);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 0.9); } write("glass-slide.wav", fades(a, 20, 150), -8); }
// glass-thud: the new unit seating in the frame (dull thud + glass ring), 0.5 s
{ const a = len(0.5); thump(a, 0, 85, 0.8, 16); modal(a, 0.01, 2300, METAL, 0.08, 30); write("glass-thud.wav", fades(a, 0, 100), -4); }
