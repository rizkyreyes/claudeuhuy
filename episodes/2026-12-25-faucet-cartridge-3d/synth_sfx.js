// Procedural faucet foley (48 kHz 16-bit mono WAV, deterministic). Writes into ./sfx/. Run: node synth_sfx.js
// kept: deny-thud, studio-hum, room-tone. New: drip-plink, ceramic-slide, water-run, cap-pop, metal-lift, cart-slide, lever-click, glass-ting, swish, valve-squeak, grit-scrape, cart-clunk.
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
const WOOD = [[1, 1, 1], [2.3, 0.45, 1.8], [3.9, 0.25, 2.6], [6.1, 0.1, 3.5]];
// deny-thud: the stinger
{ const a = len(0.6); thump(a, 0, 48, 1, 7); add(a, svf(noise(4000, 20), 220, 0.6, "low"), 0.6); write("deny-thud.wav", fades(a, 0, 80), -4); }
// studio-hum: dark studio bed for the cutaways, 4 s (loops)
{ const a = len(4), n = svf(noise(a.length, 8111), 260, 0.6, "low"); let p = 0;
  for (let i = 0; i < a.length; i++) { p += 2 * Math.PI * 55 / SR; a[i] = 0.7 * n[i] + 0.08 * Math.sin(p) + 0.04 * Math.sin(3 * p); }
  write("studio-hum.wav", fades(a, 400, 400), -26); }
// room-tone: quiet house, 4 s (loops)
{ const a = len(4), l = svf(noise(a.length, 7201), 220, 0.7, "low"), h = svf(noise(a.length, 7202), 1800, 0.5);
  for (let i = 0; i < a.length; i++) a[i] = 0.9 * l[i] + 0.08 * h[i]; write("room-tone.wav", fades(a, 400, 400), -30); }
// drip-plink: a water drop hitting water in a basin (bubble resonance), 0.35 s
{ const a = len(0.35); let p = 0; for (let i = 0; i < a.length; i++) { const t = i / SR; p += 2 * Math.PI * (900 + 1400 * Math.min(1, t / 0.05)) / SR; a[i] = Math.sin(p) * Math.exp(-t * 28); }
  add(a, svf(noise(SR * 0.004, 9601), 3000, 0.4), 0.5); write("drip-plink.wav", fades(a, 1, 60), -8); }
// ceramic-slide: two smooth ceramic plates sliding (soft glassy rub), 0.7 s
{ const a = len(0.7), n = svf(noise(a.length, 9611), t => 2600 + 600 * Math.sin(Math.PI * t / 0.7), 0.15);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 0.7); } modal(a, 0.62, 3100, [[1, 1, 1], [2.4, 0.3, 2]], 0.15, 60);
  write("ceramic-slide.wav", fades(a, 20, 80), -12); }
// water-run: a tap running into a basin, 3 s (loops)
{ const a = len(3), n = svf(noise(a.length, 9621), 1800, 0.35), l = svf(noise(a.length, 9622), 350, 0.6, "low");
  for (let i = 0; i < a.length; i++) a[i] = 0.6 * n[i] + 0.5 * l[i]; blips(a, 90, 0, 2.9, 600, 2000, 0.05, 9623, 60); write("water-run.wav", fades(a, 250, 250), -14); }
// cap-pop: a small decorative cap popping off, 0.3 s
{ const a = len(0.3); add(a, svf(noise(SR * 0.006, 9631), 2500, 0.4), 1.0); modal(a, 0.002, 2100, METAL, 0.3, 70); write("cap-pop.wav", fades(a, 0, 50), -8); }
// metal-lift: a chrome handle pulled off its stem (short scrape + ring), 0.5 s
{ const a = len(0.5), n = svf(noise(a.length, 9641), 3500, 0.3); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = 0.5 * n[i] * Math.exp(-t * 9); }
  modal(a, 0.15, 1500, METAL, 0.2, 18); write("metal-lift.wav", fades(a, 5, 120), -10); }
// cart-slide: the plastic cartridge sliding in its bore, 0.6 s
{ const a = len(0.6), n = svf(noise(a.length, 9651), 900, 0.4); for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 0.6) * (0.8 + 0.2 * Math.sin(2 * Math.PI * 30 * t)); }
  write("cart-slide.wav", fades(a, 20, 80), -11); }
// lever-click: the lever detent, 0.2 s
{ const a = len(0.2); add(a, svf(noise(SR * 0.003, 9661), 4500, 0.3), 1.0); modal(a, 0.001, 2400, METAL, 0.3, 80); write("lever-click.wav", fades(a, 0, 40), -8); }
// glass-ting: a bright ceramic ting for the seal line, 0.8 s
{ const a = len(0.8); modal(a, 0, 2600, [[1, 1, 1], [2.76, 0.4, 1.4], [5.4, 0.2, 2]], 0.5, 6); write("glass-ting.wav", fades(a, 2, 200), -10); }
// swish: a soft air swish for the swing left/right, 0.5 s
{ const a = len(0.5), n = svf(noise(a.length, 9671), t => 500 + 3000 * Math.sin(Math.PI * t / 0.5), 0.3);
  for (let i = 0; i < a.length; i++) { const t = i / SR; a[i] = n[i] * Math.sin(Math.PI * t / 0.5) ** 2; } write("swish.wav", fades(a, 10, 60), -10); }
// valve-squeak: an old compression handle screwed tight (rubber squeal), 0.7 s
{ const a = len(0.7), r = rng(9681); let ph = 0;
  for (let i = 0; i < a.length; i++) { const t = i / SR, rate = 300 + 200 * Math.sin(Math.PI * t / 0.7) + 20 * r(); ph += rate / SR; if (ph >= 1) { ph -= 1; a[i] = Math.sin(Math.PI * t / 0.7); } }
  const b = add(svf(a, 760, 0.07), svf(a, 1500, 0.1), 0.5); write("valve-squeak.wav", fades(b, 10, 100), -8); }
// grit-scrape: a grain grinding between two hard plates, 1.2 s
{ const a = len(1.2); blips(a, 160, 0, 1.15, 2500, 6500, 0.18, 9691, 300); add(a, svf(noise(a.length, 9692), 4200, 0.25), 0.25);
  for (let i = 0; i < a.length; i++) a[i] *= Math.sin(Math.PI * i / a.length); write("grit-scrape.wav", fades(a, 20, 120), -10); }
// cart-clunk: the new cartridge seating, 0.45 s
{ const a = len(0.45); thump(a, 0, 120, 0.7, 20); modal(a, 0.002, 700, [[1, 1, 1], [2.3, 0.4, 1.8]], 0.4, 35); write("cart-clunk.wav", fades(a, 0, 80), -7); }
