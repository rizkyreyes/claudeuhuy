// Procedural furnace foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, room-tone. New: furnace-hum, burner-ignite, blower-spin, inducer-whir, metal-tick, crack-snap, thermostat-click, alarm-chirp, panel-clank, dust-thud, drip-plink, wind-outside, gas-hiss.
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
// furnace-hum: basement furnace running (low rumble + 60/120 Hz hum + air), 3 s (loops)
{ const a = len(3), lo = svf(noise(a.length, 501), 180, 0.5, "low"), air = svf(noise(a.length, 502), 900, 0.8);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.8 * lo[i] + 0.25 * air[i] + 0.10 * Math.sin(2 * Math.PI * 60 * t) + 0.06 * Math.sin(2 * Math.PI * 120 * t); }
  write("furnace-hum.wav", fades(a, 250, 250), -14); }
// burner-ignite: igniter tick + gas catching with a soft whump, 1.0 s
{ const a = len(1.0); add(a, svf(noise(SR * 0.006, 511), 3500, 0.5), 0.8);
  const n = svf(noise(a.length, 512), t => 250 + 1400 * Math.min(1, t / 0.12), 0.8); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] += 0.9 * n[i] * Math.min(1, t / 0.05) * Math.exp(-t * 2.2); }
  thump(a, 0.03, 70, 0.7, 9); write("burner-ignite.wav", fades(a, 0, 150), -5); }
// blower-spin: blower wheel spinning up (rising whoosh), 2.0 s
{ const a = len(2.0), n = noise(a.length, 521), f = svf(n, t => 200 + 900 * Math.min(1, t / 1.2), 0.9);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = f[i] * Math.min(1, t / 0.9) + 0.15 * Math.sin(2 * Math.PI * (40 + 60 * Math.min(1, t / 1.2)) * t); }
  write("blower-spin.wav", fades(a, 50, 300), -8); }
// inducer-whir: small draft fan starting (whine + air), 1.5 s
{ const a = len(1.5), air = svf(noise(a.length, 531), 2200, 0.8);
  for (let i = 0; i < a.length; i++) { const t = i / SR, s = Math.min(1, t / 0.5); a[i] = 0.5 * air[i] * s + 0.25 * s * Math.sin(2 * Math.PI * (300 + 500 * s) * t); }
  write("inducer-whir.wav", fades(a, 30, 300), -9); }
// metal-tick: sheet metal ticking as it heats/cools, 0.15 s
{ const a = len(0.15); modal(a, 0, 2600, METAL, 0.5, 60); add(a, svf(noise(SR * 0.004, 541), 4000, 0.5), 0.6); write("metal-tick.wav", fades(a, 0, 30), -8); }
// crack-snap: metal giving way (sharp snap + ring + low thud), 0.8 s
{ const a = len(0.8); add(a, svf(noise(SR * 0.015, 551), 2800, 0.4), 1.0); modal(a, 0.002, 820, METAL, 0.45, 9); modal(a, 0.01, 1330, METAL, 0.25, 12);
  thump(a, 0, 55, 0.6, 8); write("crack-snap.wav", fades(a, 0, 120), -4); }
// thermostat-click: relay click on the wall, 0.25 s
{ const a = len(0.25); add(a, svf(noise(SR * 0.004, 561), 3000, 0.5), 1); modal(a, 0.001, 1900, METAL, 0.2, 70); write("thermostat-click.wav", fades(a, 0, 40), -8); }
// alarm-chirp: a short electronic double beep (not a full siren), 0.6 s
{ const a = len(0.6);
  for (const t0 of [0.0, 0.25]) { const i0 = Math.round(t0 * SR); for (let i = i0; i < i0 + SR * 0.12; i++) { const t = (i - i0) / SR; a[i] += 0.6 * Math.sign(Math.sin(2 * Math.PI * 3150 * t)) * 0.3 * Math.min(1, t / 0.005) * Math.min(1, (0.12 - t) / 0.01); } }
  write("alarm-chirp.wav", fades(a, 0, 40), -10); }
// panel-clank: furnace door lifted off, 0.6 s
{ const a = len(0.6); add(a, svf(noise(SR * 0.01, 571), 1800, 0.5), 0.8); modal(a, 0, 420, METAL, 0.4, 10); modal(a, 0.05, 610, METAL, 0.2, 14);
  write("panel-clank.wav", fades(a, 0, 120), -6); }
// dust-thud: soft dusty clumps hitting the floor, 0.4 s
{ const a = len(0.4); thump(a, 0, 90, 0.8, 20); add(a, svf(noise(SR * 0.06, 581), 700, 0.6, "low"), 0.6); write("dust-thud.wav", fades(a, 0, 80), -9); }
// drip-plink: condensate drip into the floor drain, 0.3 s
{ const a = len(0.3), i0 = 0; for (let i = i0; i < a.length; i++) { const t = i / SR; a[i] = Math.sin(2 * Math.PI * 1400 * (1 + 0.8 * t) * t) * Math.exp(-t * 30); } write("drip-plink.wav", fades(a, 0, 40), -12); }
// wind-outside: winter wind (slow swelling band noise), 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 591), t => 500 + 250 * Math.sin(2 * Math.PI * 0.4 * t), 0.9);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * (0.6 + 0.4 * Math.sin(2 * Math.PI * 0.33 * t)); }
  write("wind-outside.wav", fades(a, 300, 300), -16); }
// gas-hiss: exhaust slipping through a crack (thin hiss), 1.5 s
{ const a = len(1.5), h = svf(noise(a.length, 601), 5600, 0.7); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = h[i] * Math.min(1, t / 0.15); }
  write("gas-hiss.wav", fades(a, 0, 300), -12); }
