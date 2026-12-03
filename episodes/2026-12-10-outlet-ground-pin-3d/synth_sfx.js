// Procedural outlet-ground foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, room-tone, splash. New: mains-hum, spark-crackle, breaker-clunk, power-down, prong-snap, pin-tink, plug-click, tester-beep, wire-creak.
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
// splash: water filling the washer tub, 2.0 s
{ const a = len(2.0); add(a, svf(noise(a.length, 991), 1300, 0.7), 0.35); blips(a, 60, 0, 1.9, 400, 1100, 0.2, 992, 35);
  write("splash.wav", fades(a, 80, 300), -11); }
// mains-hum: 60 Hz electrical hum with harmonics (loops), 3 s
{ const a = len(3);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.6 * Math.sin(2 * Math.PI * 60 * t) + 0.35 * Math.sin(2 * Math.PI * 120 * t) + 0.18 * Math.sin(2 * Math.PI * 180 * t) + 0.08 * Math.sin(2 * Math.PI * 300 * t); }
  add(a, svf(noise(a.length, 7001), 2400, 0.9), 0.02); write("mains-hum.wav", fades(a, 300, 300), -18); }
// spark-crackle: a live wire arcing on metal, 0.9 s
{ const a = len(0.9), r = rng(7011);
  for (let k = 0; k < 70; k++) { const t0 = 0.85 * Math.pow(Math.abs(r()), 1.6); add(a, svf(noise(SR * 0.006, 7012 + k), 2500 + 4500 * Math.abs(r()), 0.4), 0.7 * (1 - t0), t0); }
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 0.15 * Math.sin(2 * Math.PI * 120 * t) * Math.exp(-t * 4); }
  write("spark-crackle.wav", fades(a, 0, 150), -6); }
// breaker-clunk: the breaker trips (sharp click + plastic/metal clunk), 0.6 s
{ const a = len(0.6); add(a, svf(noise(SR * 0.004, 7021), 4200, 0.3), 1.0); modal(a, 0.003, 980, METAL, 0.35, 30); thump(a, 0.004, 140, 0.6, 26);
  write("breaker-clunk.wav", fades(a, 0, 120), -4); }
// power-down: hum sliding down and out, 1.2 s
{ const a = len(1.2); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR, f = 120 * Math.exp(-t * 2.2) + 25; ph += 2 * Math.PI * f / SR; a[i] = (Math.sin(ph) + 0.4 * Math.sin(2 * ph)) * Math.exp(-t * 2.5); }
  write("power-down.wav", fades(a, 10, 200), -9); }
// prong-snap: metal pin snapping off, 0.5 s
{ const a = len(0.5); add(a, svf(noise(SR * 0.012, 7031), 3800, 0.35), 1.0); modal(a, 0.002, 2300, METAL, 0.4, 24);
  write("prong-snap.wav", fades(a, 0, 100), -5); }
// pin-tink: the little pin bouncing on the tile floor, 0.9 s
{ const a = len(0.9); for (const [t0, g] of [[0, 1], [0.22, 0.55], [0.38, 0.3], [0.5, 0.15]]) modal(a, t0, 3100, METAL, 0.4 * g, 40);
  write("pin-tink.wav", fades(a, 0, 150), -8); }
// plug-click: plug / tester seated in the outlet, 0.3 s
{ const a = len(0.3); add(a, svf(noise(SR * 0.005, 7041), 2600, 0.4), 0.9); thump(a, 0.002, 220, 0.5, 40); add(a, svf(noise(SR * 0.004, 7042), 3400, 0.4), 0.6, 0.06);
  write("plug-click.wav", fades(a, 0, 60), -6); }
// tester-beep: two short soft beeps as the lamps light, 0.6 s
{ const a = len(0.6);
  for (const t0 of [0.0, 0.22]) for (let i = Math.round(t0 * SR); i < Math.round((t0 + 0.12) * SR); i++) { const t = i / SR - t0; a[i] += Math.sin(2 * Math.PI * 1760 * t) * Math.sin(Math.PI * t / 0.12); }
  write("tester-beep.wav", fades(a, 5, 60), -12); }
// wire-creak: the loose lead slipping off its terminal (metal scrape), 0.8 s
{ const a = len(0.8); add(a, svf(noise(a.length, 7051), t => 900 + 1400 * t, 3.0), 0.3); modal(a, 0.6, 1700, METAL, 0.25, 30);
  write("wire-creak.wav", fades(a, 40, 120), -9); }
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// room-tone: quiet hallway (low air + faint hum), 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 9051), 300, 0.4, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] + 0.05 * Math.sin(2 * Math.PI * 120 * t); }
  write("room-tone.wav", fades(a, 300, 300), -20); }
