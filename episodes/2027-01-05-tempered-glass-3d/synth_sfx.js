// Procedural tempered-glass foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// reused kit from gas-stove-igniter-3d + tankless-water-heater-3d; new here: glass-shatter, glass-tinkle, furnace-roar, air-jets, crack-run, stress-hum, glass-clink, hinge-creak.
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
const WOOD = [[1, 1, 1], [2.3, 0.45, 1.8], [3.9, 0.25, 2.6], [6.1, 0.1, 3.5]];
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
// studio-hum: dark studio bed for the macro sets, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8111), 260, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 55 / SR; a[i] = 0.7 * n[i] + 0.08 * Math.sin(p) + 0.04 * Math.sin(3 * p); }
  write("studio-hum.wav", fades(a, 400, 400), -26); }
// room-tone: quiet kitchen, 4 s (loops)
{ const a = len(4), l = svf(noise(a.length, 7201), 220, 0.7, "low"), h = svf(noise(a.length, 7202), 1800, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.9 * l[i] + 0.08 * h[i]; write("room-tone.wav", fades(a, 400, 400), -30); }
// mains-hum: quiet 60 Hz hum bed inside the module, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 9571), 300, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 60 / SR; a[i] = 0.4 * Math.sin(p) + 0.2 * Math.sin(2 * p) + 0.08 * Math.sin(3 * p) + 0.5 * n[i]; } write("mains-hum.wav", fades(a, 300, 300), -22); }
// spark-snap: the igniter "tick": a hard snap + a crisp crackle + tiny metallic ring, 0.18 s
{ const a = len(0.18); add(a, svf(noise(SR * 0.0025, 12001), 6500, 0.25), 1.0); add(a, svf(noise(SR * 0.02, 12002), 3500, 0.3), 0.35, 0.001);
  modal(a, 0.0005, 4200, METAL, 0.12, 120); write("spark-snap.wav", fades(a, 0, 40), -5); }
// gas-hiss: gas rushing out of a burner, 1.6 s (loops)
{ const a = len(1.6), n = svf(noise(a.length, 12011), 5200, 0.25), m = svf(noise(a.length, 12012), 1800, 0.5);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (0.8 * n[i] + 0.25 * m[i]) * Math.min(1, t / 0.12); } write("gas-hiss.wav", fades(a, 30, 300), -13); }
// flame-whump: soft ignition puff (low whoosh + body), 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 12021), t => 180 + 900 * Math.exp(-t * 6), 0.5, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.min(1, t / 0.01) * Math.exp(-t * 3.2); } thump(a, 0.004, 70, 0.4, 10); write("flame-whump.wav", fades(a, 0, 200), -6); }
// burner-roar: a lit burner's soft roar, 2.0 s (loops)
{ const a = len(2.0), n = svf(noise(a.length, 12031), 420, 0.5, "low"), h = svf(noise(a.length, 12032), 2600, 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (0.9 * n[i] + 0.12 * h[i]) * (0.85 + 0.15 * Math.sin(2 * Math.PI * 7 * t)); } write("burner-roar.wav", fades(a, 200, 300), -16); }
// knob-detent: a plastic knob turning past its detent, 0.3 s
{ const a = len(0.3); [0, 0.07].forEach((t, k) => { add(a, svf(noise(SR * 0.004, 12041 + k), 2600, 0.35), 0.8 - 0.3 * k, t); modal(a, t + 0.001, 900, WOOD, 0.3, 60); });
  write("knob-detent.wav", fades(a, 0, 60), -7); }
// contact-tick: two copper leaves touching, 0.15 s
{ const a = len(0.15); add(a, svf(noise(SR * 0.0015, 12051), 7000, 0.3), 1.0); modal(a, 0.0005, 3100, METAL, 0.2, 110); write("contact-tick.wav", fades(a, 0, 30), -9); }
// grate-clatter: cast-iron grates landing on stone, 1.0 s
{ const a = len(1.0); const r = rng(12061);
  [0, 0.09, 0.17, 0.3].forEach((t, k) => { add(a, svf(noise(SR * 0.01, 12062 + k), 1800, 0.4), 0.9 * Math.pow(0.6, k), t); modal(a, t + 0.001, 380 + 90 * r(), METAL, 0.55 * Math.pow(0.6, k), 14); thump(a, t + 0.001, 90, 0.4 * Math.pow(0.6, k), 18); });
  write("grate-clatter.wav", fades(a, 0, 200), -5); }
// plate-lift: an air whoosh as the cooktop lifts, 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 12071), t => 300 + 2000 * Math.sin(Math.PI * Math.min(1, t / 0.8)), 0.4);
  for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.sin(Math.PI * i / a.length); write("plate-lift.wav", fades(a, 10, 150), -9); }
// charge-whine: a quick rising capacitor whine (one per pulse), 0.32 s
{ const a = len(0.32); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (2200 + 5000 * t / 0.32) / SR; a[i] = 0.5 * Math.sin(p) * Math.min(1, t / 0.02) * (1 - t / 0.32); } write("charge-whine.wav", fades(a, 5, 20), -18); }
// glow-hum: the oven igniter heating: a hum that rises in pitch + level over 4 s
{ const a = len(4), n = svf(noise(a.length, 12081), 700, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (60 + 40 * t / 4) / SR; a[i] = (0.35 * Math.sin(p) + 0.2 * Math.sin(2 * p) + 0.4 * n[i]) * (0.25 + 0.75 * t / 4); }
  write("glow-hum.wav", fades(a, 200, 300), -14); }
// valve-clunk: the bimetal valve snapping open, 0.5 s
{ const a = len(0.5); add(a, svf(noise(SR * 0.006, 12091), 1400, 0.4), 0.8); modal(a, 0.001, 520, METAL, 0.6, 20); thump(a, 0.001, 75, 0.6, 16); write("valve-clunk.wav", fades(a, 0, 120), -5); }
// water-drip: a single drop, 0.3 s
{ const a = len(0.3); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (900 + 1600 * Math.exp(-t * 40)) / SR; a[i] = Math.sin(p) * Math.exp(-t * 28); } write("water-drip.wav", fades(a, 1, 60), -10); }
// water-rush: water running through copper, 2.0 s (loops)
{ const a = len(2.0), n = svf(noise(a.length, 13001), 1400, 0.7), l = svf(noise(a.length, 13002), 300, 0.6, "low");
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = (0.6 * n[i] + 0.5 * l[i]) * (0.85 + 0.15 * Math.sin(2 * Math.PI * 3.1 * t)); }
  blips(a, 14, 0, 2.0, 500, 1400, 0.08, 13003); write("water-rush.wav", fades(a, 200, 300), -16); }
// fan-whir: combustion blower spinning up then steady, 2.4 s
{ const a = len(2.4), n = svf(noise(a.length, 13011), 900, 0.5); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR, u = Math.min(1, t / 0.6); p += 2 * Math.PI * (60 + 160 * u) / SR; a[i] = (0.35 * Math.sin(p) + 0.15 * Math.sin(3 * p) + 0.5 * n[i]) * (0.3 + 0.7 * u); }
  write("fan-whir.wav", fades(a, 20, 300), -14); }
// crust-crackle: mineral scale forming / cracking, 1.2 s
{ const a = len(1.2); const r = rng(13021);
  for (let k = 0; k < 40; k++) { const t = 1.1 * Math.abs(r()); add(a, svf(noise(SR * 0.003, 13022 + k), 3000 + 2500 * Math.abs(r()), 0.3), 0.3 + 0.4 * Math.abs(r()), t); }
  write("crust-crackle.wav", fades(a, 10, 200), -10); }
// vinegar-fizz: acid on scale, 2.0 s (loops)
{ const a = len(2.0), n = svf(noise(a.length, 13031), 6500, 0.3); for (let i = 0; i < a.length; i++) a[i] = 0.5 * n[i];
  blips(a, 60, 0, 2.0, 1800, 4200, 0.25, 13032, 60); write("vinegar-fizz.wav", fades(a, 200, 300), -15); }
// overheat-alarm: two short warning beeps, 0.7 s
{ const a = len(0.7); [0, 0.32].forEach(t0 => { const i0 = Math.round(t0 * SR); let p = 0;
  for (let i = i0; i < i0 + SR * 0.2; i++) { p += 2 * Math.PI * 1760 / SR; a[i] += 0.5 * Math.sign(Math.sin(p)) * 0.3 + 0.3 * Math.sin(p); } });
  write("overheat-alarm.wav", fades(a, 5, 40), -12); }
// turbine-tick: flow-sensor rotor starting to spin, 0.6 s
{ const a = len(0.6); for (let k = 0; k < 14; k++) { const t = 0.6 * (1 - Math.pow(1 - k / 14, 1.6)); add(a, svf(noise(SR * 0.002, 13041 + k), 4800, 0.3), 0.5, t); }
  write("turbine-tick.wav", fades(a, 0, 80), -12); }

// glass-shatter: tempered glass letting go: sharp crack + dense burst of tiny glassy hits, 1.8 s
{ const a = len(1.8); const r = rng(15001); add(a, svf(noise(SR * 0.01, 15002), 5000, 0.3), 1.0); thump(a, 0.002, 80, 0.4, 10);
  for (let k = 0; k < 220; k++) { const t = 0.01 + 1.6 * Math.pow(Math.abs(r()), 1.8); modal(a, t, 2500 + 5000 * Math.abs(r()), METAL, 0.06 * (1 - t / 1.8), 90); }
  write("glass-shatter.wav", fades(a, 0, 300), -3); }
// glass-tinkle: last pieces settling, 1.2 s
{ const a = len(1.2); const r = rng(15011); for (let k = 0; k < 40; k++) modal(a, 1.1 * Math.abs(r()), 3000 + 4000 * Math.abs(r()), METAL, 0.08, 70); write("glass-tinkle.wav", fades(a, 0, 200), -10); }
// furnace-roar: tempering furnace / heat-soak oven, 2 s (loops)
{ const a = len(2.0), n = svf(noise(a.length, 15021), 260, 0.5, "low"); for (let i = 0; i < a.length; i++) a[i] = n[i] * (0.9 + 0.1 * Math.sin(2 * Math.PI * 5 * i / SR)); write("furnace-roar.wav", fades(a, 200, 300), -14); }
// air-jets: quench blowers, 2 s (loops)
{ const a = len(2.0), n = svf(noise(a.length, 15031), 3800, 0.4); for (let i = 0; i < a.length; i++) a[i] = 0.8 * n[i]; write("air-jets.wav", fades(a, 60, 300), -13); }
// crack-run: a crack racing through glass, 0.6 s
{ const a = len(0.6); const r = rng(15041); for (let k = 0; k < 30; k++) add(a, svf(noise(SR * 0.002, 15042 + k), 6000, 0.3), 0.5, 0.45 * k / 30 + 0.01 * r());
  write("crack-run.wav", fades(a, 0, 100), -6); }
// stress-hum: tense low drone for stored energy, 3 s (loops)
{ const a = len(3.0); let p = 0; for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 70 / SR; a[i] = 0.5 * Math.sin(p) + 0.2 * Math.sin(2.01 * p) + 0.1 * Math.sin(3.03 * p); } write("stress-hum.wav", fades(a, 300, 300), -20); }
// glass-clink: door edge knocking metal, 0.5 s
{ const a = len(0.5); add(a, svf(noise(SR * 0.002, 15051), 5500, 0.3), 0.6); modal(a, 0.001, 2200, METAL, 0.5, 22); write("glass-clink.wav", fades(a, 0, 120), -6); }
// hinge-creak: door swinging on its hinge, 0.7 s
{ const a = len(0.7); let p = 0; const r = rng(15061);
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (300 + 200 * t + 30 * r()) / SR; a[i] = Math.sign(Math.sin(p)) * 0.2 * Math.sin(Math.PI * t / 0.7); }
  write("hinge-creak.wav", fades(a, 10, 100), -14); }
