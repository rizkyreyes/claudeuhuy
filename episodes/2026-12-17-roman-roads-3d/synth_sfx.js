// Procedural Roman-road foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, drip, trickle. New: summer-wind, rain-hiss, asphalt-crunch, crack-snap, wood-knock, string-ping, stake-tick, shovel-scrape, dirt-thump, stone-clack, stone-thud, gravel-pour, rammer-thump, block-click, cart-rumble, layer-tick.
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
// summer-wind: warm dry breeze with soft gusts, 4 s (loops)
{ const a = len(4), n = noise(a.length, 9002); const w = svf(n, t => 520 + 300 * Math.sin(2 * Math.PI * t / 4) ** 2, 0.4);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = w[i] * (0.5 + 0.5 * Math.sin(2 * Math.PI * t / 4) ** 2); }
  write("summer-wind.wav", fades(a, 400, 400), -24); }
// rain-hiss: steady rain on stone / asphalt, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 1201), 5200, 0.6), d = svf(noise(a.length, 1202), 1400, 0.8); blips(a, 160, 0, 2.95, 1800, 4200, 0.12, 1203, 120);
  for (let i = 0; i < a.length; i++) a[i] += 0.7 * n[i] + 0.25 * d[i]; write("rain-hiss.wav", fades(a, 300, 300), -16); }
// drip: single water drop, 0.3 s
{ const a = len(0.3); let p = 0; for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (900 + 2200 * t) / SR; a[i] = Math.sin(p) * Math.exp(-t * 30); }
  write("drip.wav", fades(a, 1, 40), -6); }
// trickle: water running off the crown / through the stones, 2.5 s
{ const a = len(2.5); blips(a, 120, 0, 2.4, 1200, 2600, 0.35, 9971, 60); add(a, svf(noise(a.length, 9972), 2000, 0.5), 0.12); write("trickle.wav", fades(a, 200, 400), -12); }
// asphalt-crunch: the pothole caves in (crumbling chunks + low thud), 1.0 s
{ const a = len(1.0), r = rng(1301); thump(a, 0.02, 55, 0.9, 8);
  for (let k = 0; k < 40; k++) { const t0 = 0.6 * Math.abs(r()) ** 1.5; modal(a, t0, 400 + 1800 * Math.abs(r()), [[1, 1, 1], [2.4, 0.4, 2]], 0.12 + 0.1 * Math.abs(r()), 90); }
  add(a, svf(noise(a.length, 1302), 900, 0.5), 0.35); write("asphalt-crunch.wav", fades(a, 0, 150), -4); }
// crack-snap: surface cracking, 0.6 s
{ const a = len(0.6); add(a, svf(noise(6000, 1401), 3800, 0.3, "high"), 0.9); modal(a, 0, 1500, [[1, 1, 1], [3.1, 0.5, 2]], 0.3, 50); thump(a, 0.03, 90, 0.3, 20); write("crack-snap.wav", fades(a, 0, 120), -5); }
// wood-knock: groma pole planted, 0.4 s
{ const a = len(0.4); modal(a, 0, 320, [[1, 1, 1], [2.6, 0.5, 1.6], [4.1, 0.2, 2.4]], 0.7, 30); thump(a, 0, 110, 0.5, 25); write("wood-knock.wav", fades(a, 0, 60), -5); }
// string-ping: plumb lines settle, 0.6 s
{ const a = len(0.6); modal(a, 0, 880, [[1, 1, 1], [2.01, 0.4, 1.3], [3.02, 0.2, 1.8]], 0.5, 9); write("string-ping.wav", fades(a, 2, 120), -9); }
// stake-tick: a survey stake pops up, 0.2 s
{ const a = len(0.2); modal(a, 0, 600, [[1, 1, 1], [2.3, 0.4, 2]], 0.6, 45); add(a, svf(noise(1500, 1501), 2500, 0.5), 0.3); write("stake-tick.wav", fades(a, 0, 40), -7); }
// shovel-scrape: digging the ditch, 0.8 s
{ const a = len(0.8), n = svf(noise(a.length, 1601), t => 900 + 1500 * t, 0.5); for (let i = 0; i < a.length; i++) a[i] = n[i] * Math.sin(Math.PI * i / a.length) ** 0.6;
  modal(a, 0.02, 1300, METAL, 0.2, 40); write("shovel-scrape.wav", a, -7); }
// dirt-thump: earth dumped on the bank, 0.6 s
{ const a = len(0.6); thump(a, 0, 62, 0.9, 10); add(a, svf(noise(a.length, 1701), 600, 0.6, "low"), 0.7); write("dirt-thump.wav", fades(a, 0, 150), -5); }
// stone-thud: a big stone lands, 0.5 s
{ const a = len(0.5); thump(a, 0, 80, 1, 14); modal(a, 0, 520, [[1, 1, 1], [2.2, 0.5, 1.8], [3.7, 0.25, 2.6]], 0.35, 35); add(a, svf(noise(2500, 1801), 1200, 0.6), 0.3); write("stone-thud.wav", fades(a, 0, 80), -4); }
// stone-clack: two stones knocking, 0.3 s
{ const a = len(0.3); modal(a, 0, 1450, [[1, 1, 1], [2.7, 0.5, 1.8], [4.6, 0.3, 2.6]], 0.6, 60); add(a, svf(noise(1200, 1901), 3000, 0.4), 0.3); write("stone-clack.wav", fades(a, 0, 40), -6); }
// gravel-pour: crushed rock / gravel poured in, 1.6 s
{ const a = len(1.6), r = rng(2001); for (let k = 0; k < 420; k++) { const t0 = 1.5 * Math.abs(r()); modal(a, t0, 900 + 3000 * Math.abs(r()), [[1, 1, 1], [2.4, 0.4, 2]], 0.05 + 0.06 * Math.abs(r()), 140); }
  add(a, svf(noise(a.length, 2002), 1600, 0.5), 0.2); for (let i = 0; i < a.length; i++) a[i] *= Math.sin(Math.PI * i / a.length) ** 0.5; write("gravel-pour.wav", fades(a, 30, 200), -8); }
// rammer-thump: wooden rammer pounding gravel, 0.45 s
{ const a = len(0.45); thump(a, 0, 58, 1, 16); modal(a, 0, 260, [[1, 1, 1], [2.5, 0.4, 2]], 0.35, 40); add(a, svf(noise(2500, 2101), 1500, 0.5), 0.35); write("rammer-thump.wav", fades(a, 0, 60), -4); }
// block-click: a basalt paving block drops into place, 0.3 s
{ const a = len(0.3); thump(a, 0, 120, 0.6, 30); modal(a, 0.005, 1050, [[1, 1, 1], [2.9, 0.5, 2], [5.1, 0.25, 3]], 0.5, 55); write("block-click.wav", fades(a, 0, 40), -6); }
// cart-rumble: distant wooden wheels on stone (no voices), 3 s (loops)
{ const a = len(3), r = rng(2201); const n = svf(noise(a.length, 2202), 160, 0.7, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.8 * n[i];
  for (let t = 0.05; t < 2.95; t += 0.11 + 0.05 * Math.abs(r())) modal(a, t, 180 + 60 * Math.abs(r()), [[1, 1, 1], [2.2, 0.4, 2]], 0.15, 45);
  write("cart-rumble.wav", fades(a, 400, 400), -18); }
// layer-tick: rising ticks for the 5 layers lighting up, 0.15 s
{ const a = len(0.15); modal(a, 0, 1900, [[1, 1, 1], [2.0, 0.3, 1.5]], 0.6, 70); write("layer-tick.wav", fades(a, 0, 30), -8); }
