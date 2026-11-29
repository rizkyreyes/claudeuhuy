// Procedural gas meter + regulator foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept from breaker: deny-thud, room-tone, fire-crackle. New: gas-hiss, valve-clunk, spring-creak, bellows-tick, meter-tick, vent-breath, wind-outside,
// snow-thud, broom-sweep, burner-whoosh, drip-plink, rumble-boom.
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
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// room-tone: quiet hallway (low air + faint hum), 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 9051), 300, 0.4, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = lo[i] + 0.05 * Math.sin(2 * Math.PI * 120 * t); }
  write("room-tone.wav", fades(a, 300, 300), -20); }
// fire-crackle: small fire inside the wall (roar + pops), 2.5 s (loops)
{ const a = len(2.5), lo = svf(noise(a.length, 141), 400, 0.5, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.6 * lo[i];
  blips(a, 26, 0.05, 2.4, 900, 2600, 0.5, 142, 120);
  write("fire-crackle.wav", fades(a, 200, 200), -10); }
// gas-hiss: escaping gas (bright band noise), 1.6 s
{ const a = len(1.6), h = svf(noise(a.length, 301), 5200, 0.35);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = h[i] * Math.min(1, t / 0.12) * (0.85 + 0.15 * Math.sin(2 * Math.PI * 7 * t)); }
  write("gas-hiss.wav", fades(a, 0, 300), -10); }
// valve-clunk: valve disc seats on the orifice (dull metal clunk), 0.5 s
{ const a = len(0.5); thump(a, 0, 120, 0.8, 22); modal(a, 0.002, 1250, METAL, 0.3, 40); add(a, svf(noise(400, 311), 1800, 0.5), 0.5);
  write("valve-clunk.wav", fades(a, 0, 80), -4); }
// spring-creak: coil spring compressing (metallic boing + creak), 0.8 s
{ const a = len(0.8), i0 = 0;
  for (let i = i0; i < a.length; i++) { const t = i / SR; a[i] = 0.5 * Math.sin(2 * Math.PI * (380 + 120 * Math.sin(t * 9)) * t) * Math.exp(-t * 5); }
  add(a, svf(noise(a.length, 321), 2200, 0.2), 0.12); write("spring-creak.wav", fades(a, 0, 150), -9); }
// bellows-tick: meter mechanism stroke (soft leathery puff + tiny tick), 0.3 s
{ const a = len(0.3); add(a, svf(noise(SR * 0.12, 331), 900, 0.6), 0.6); modal(a, 0.01, 2900, [[1, 1, 1], [2.3, 0.4, 2]], 0.2, 90);
  write("bellows-tick.wav", fades(a, 0, 60), -10); }
// meter-tick: register dial step, 0.12 s
{ const a = len(0.12); modal(a, 0, 4200, [[1, 1, 1], [1.9, 0.5, 2]], 0.6, 120); write("meter-tick.wav", fades(a, 0, 30), -8); }
// vent-breath: air in/out of the vent (slow filtered swell), 0.8 s
{ const a = len(0.8), b = svf(noise(a.length, 341), 1400, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = b[i] * Math.sin(Math.PI * t / 0.8); }
  write("vent-breath.wav", fades(a, 20, 20), -14); }
// wind-outside: winter wind, 3 s (loops)
{ const a = len(3), b = svf(noise(a.length, 351), t => 500 + 300 * Math.sin(t * 2.1), 0.4);
  for (let i = 0; i < a.length; i++) a[i] = b[i]; write("wind-outside.wav", fades(a, 300, 300), -16); }
// snow-thud: a chunk of snow hits the ground, 0.4 s
{ const a = len(0.4); thump(a, 0, 70, 0.7, 18); add(a, svf(noise(SR * 0.2, 361), 700, 0.6, "low"), 0.8); write("snow-thud.wav", fades(a, 0, 80), -6); }
// broom-sweep: soft bristles across snow, 0.6 s
{ const a = len(0.6), b = svf(noise(a.length, 371), 3200, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = b[i] * Math.sin(Math.PI * t / 0.6) ** 2; } write("broom-sweep.wav", fades(a, 10, 50), -8); }
// burner-whoosh: gas burner lights (soft whump + steady roar), 1.5 s
{ const a = len(1.5), lo = svf(noise(a.length, 381), 450, 0.5, "low"); thump(a, 0.02, 60, 0.6, 12);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 0.7 * lo[i] * Math.min(1, t / 0.05); } write("burner-whoosh.wav", fades(a, 0, 300), -8); }
// drip-plink: odorant drop falls into the pipe, 0.4 s
{ const a = len(0.4); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = Math.sin(2 * Math.PI * (900 + 1400 * Math.exp(-t * 40)) * t) * Math.exp(-t * 18); }
  write("drip-plink.wav", fades(a, 0, 80), -8); }
// rumble-boom: distant low boom (no detail, for the 1937 beat), 1.6 s
{ const a = len(1.6); thump(a, 0, 38, 1.0, 3.5); add(a, svf(noise(a.length, 391), 160, 0.5, "low"), 0.9);
  write("rumble-boom.wav", fades(a, 0, 400), -3); }
