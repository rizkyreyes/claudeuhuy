// Procedural bathroom-fan / attic foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kit reused from freezer-defrost-heater-3d: fan-whir (fan running), wind-gust (winter + yard), water-drip, crystal-tink (frost, nail), ice-crack (frost melting), switch-click (fan switch), flap-tick (cap flap), wet-sizzle (steam hiss), deny-thud, studio-hum.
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
// water-drip: a single drop, 0.3 s
{ const a = len(0.3); let p = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (900 + 1600 * Math.exp(-t * 40)) / SR; a[i] = Math.sin(p) * Math.exp(-t * 28); } write("water-drip.wav", fades(a, 1, 60), -10); }
// concrete-crack: a sharp crack + grit, 0.7 s
{ const a = len(0.7); add(a, svf(noise(SR * 0.006, 14051), 2400, 0.3), 1.0); modal(a, 0.001, 700, WOOD, 0.4, 25); thump(a, 0.001, 60, 0.4, 12);
  add(a, svf(noise(SR * 0.3, 14052), 3000, 0.4), 0.15, 0.02); write("concrete-crack.wav", fades(a, 0, 150), -4); }
// wet-sizzle: water leaving the fresh slab (soft fizz), 2 s (loops)
{ const a = len(2), n = svf(noise(a.length, 15031), 6000, 0.3); blips(a, 40, 0, 1.9, 2500, 5200, 0.25, 15032, 60);
  for (let i = 0; i < a.length; i++) a[i] += 0.3 * n[i]; write("wet-sizzle.wav", fades(a, 200, 300), -20); }
// splash: water hitting water / basin brimming over, 0.7 s
{ const a = len(0.7); add(a, svf(noise(a.length, 3301), 2600, 0.5), 0.8); thump(a, 0, 140, 0.4, 25); blips(a, 30, 0.02, 0.5, 900, 2400, 0.35, 3302, 55);
  for (let i = 0; i < a.length; i++) a[i] *= Math.exp(-i / SR * 6); write("splash.wav", fades(a, 2, 150), -6); }
// crumble: soil chunks breaking off the tunnel roof, 1.2 s
{ const a = len(1.2); for (let k = 0; k < 14; k++) { const t0 = 0.03 + k * 0.07 + 0.03 * Math.sin(k * 7.1); thump(a, t0, 70 + 15 * (k % 4), 0.35, 18); }
  add(a, svf(noise(a.length, 7301), 900, 0.5, "low"), 0.4); write("crumble.wav", fades(a, 0, 250), -5); }
// stone-thud: a big stone lands, 0.5 s
{ const a = len(0.5); thump(a, 0, 80, 1, 14); modal(a, 0, 520, [[1, 1, 1], [2.2, 0.5, 1.8], [3.7, 0.25, 2.6]], 0.35, 35); add(a, svf(noise(2500, 1801), 1200, 0.6), 0.3); write("stone-thud.wav", fades(a, 0, 80), -4); }
// soup-pour: thick sticky rice soup poured into lime, 1.0 s
{ const a = len(1.0), n = svf(noise(a.length, 9601), 900, 0.6);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.5 * n[i] * Math.sin(Math.PI * t) ** 0.5; }
  blips(a, 45, 0.05, 0.95, 250, 700, 0.35, 9602, 22); write("soup-pour.wav", fades(a, 30, 150), -8); }
// crystal-tink: small glassy crystals settling, 0.25 s
{ const a = len(0.25); modal(a, 0, 3200, [[1, 1, 1], [2.9, 0.5, 2], [5.1, 0.2, 3]], 0.6, 40); modal(a, 0.06, 4100, [[1, 1, 1], [2.5, 0.4, 2]], 0.4, 50);
  write("crystal-tink.wav", fades(a, 0, 40), -8); }
// slime-squelch: algae/sludge building up, 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 30301), t => 300 + 500 * Math.sin(Math.PI * t / 0.8), 0.4); blips(a, 8, 0.05, 0.6, 150, 380, 0.4, 30302, 18);
  for (let i = 0; i < a.length; i++) a[i] += 0.5 * n[i] * Math.sin(Math.PI * i / a.length); write("slime-squelch.wav", fades(a, 20, 150), -8); }
// switch-click: float switch tripping, 0.15 s
{ const a = len(0.15); modal(a, 0, 2400, [[1, 1, 1], [2.3, 0.5, 2]], 0.6, 80); add(a, svf(noise(400, 30401), 4000, 0.4), 0.5); write("switch-click.wav", fades(a, 0, 30), -6); }
// rain-bed: steady rain on a house (hiss + patter), 4 s (loops)
{ const a = len(4), h = svf(noise(a.length, 40101), 3600, 0.5), l = svf(noise(a.length, 40102), 500, 0.6, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.6 * h[i] + 0.4 * l[i]; blips(a, 160, 0, 3.9, 1800, 4200, 0.12, 40103, 70); write("rain-bed.wav", fades(a, 400, 400), -18); }
// wind-gust: a gust pushing at the window, 1.4 s
{ const a = len(1.4), n = svf(noise(a.length, 40201), t => 300 + 700 * Math.sin(Math.PI * t / 1.4), 0.3);
  for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.sin(Math.PI * i / a.length); write("wind-gust.wav", fades(a, 50, 200), -8); }
// flap-tick: the little weep flap swinging, 0.12 s
{ const a = len(0.12); modal(a, 0, 1900, [[1, 1, 1], [2.6, 0.4, 2]], 0.5, 90); write("flap-tick.wav", fades(a, 0, 20), -8); }
// caulk-squeeze: a caulk gun bead, 1.0 s
{ const a = len(1.0), n = svf(noise(a.length, 40401), 900, 0.5); blips(a, 20, 0.05, 0.9, 200, 500, 0.3, 40402, 25);
  for (let i = 0; i < a.length; i++) a[i] += 0.4 * n[i]; write("caulk-squeeze.wav", fades(a, 30, 150), -9); }
// compressor-hum: fridge compressor running (60/120 Hz buzz + rattle), 4 s (loops)
{ const a = len(4.0);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.6 * Math.sin(2 * Math.PI * 60 * t) + 0.35 * Math.sin(2 * Math.PI * 120 * t) + 0.12 * Math.sin(2 * Math.PI * 180 * t); }
  add(a, svf(noise(a.length, 60601), 400, 0.5, "low"), 0.15); write("compressor-hum.wav", fades(a, 300, 300), -22); }
// fan-whir: small evaporator fan (blade tone + air), 4 s (loops)
{ const a = len(4.0), n = svf(noise(a.length, 70701), 1400, 0.7);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.5 * n[i] + 0.25 * Math.sin(2 * Math.PI * 210 * t) * (0.8 + 0.2 * Math.sin(2 * Math.PI * 35 * t)); }
  write("fan-whir.wav", fades(a, 300, 300), -22); }
// door-seal: freezer door unsticking from its gasket (suction pop + soft thud), 0.6 s
{ const a = len(0.6); thump(a, 0.02, 90, 0.6, 18); add(a, svf(noise(SR * 0.12, 80801), 700, 0.5), 0.8, 0.0); add(a, svf(noise(SR * 0.3, 80802), 2500, 0.6, "high"), 0.15, 0.05);
  write("door-seal.wav", fades(a, 0, 120), -6); }
// ice-crack: frost chunks cracking off the coil, 0.6 s
{ const a = len(0.6); for (let k = 0; k < 6; k++) modal(a, 0.02 + 0.07 * k, 2600 + 500 * k, [[1, 1, 1], [2.7, 0.5, 2.2], [4.1, 0.3, 3]], 0.25, 60);
  add(a, svf(noise(SR * 0.4, 90901), 5000, 0.5), 0.25, 0.0); write("ice-crack.wav", fades(a, 0, 120), -6); }
