// Fetch Poly Haven (CC0) assets by id into pipeline3d/assets/polyhaven/<id>/ (cached, MD5-checked).
//   node bin/ph-fetch.mjs <id> [id ...]      or      node bin/ph-fetch.mjs --list <episode>/polyhaven.txt
// Textures: 2k JPG Diffuse, nor_gl, Rough, Displacement (+ AO if present). HDRIs: 4k .hdr.
import fs from "fs"; import path from "path"; import crypto from "crypto"; import { fileURLToPath } from "url";
const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "assets", "polyhaven");
const H = { "User-Agent": "hiyh-3d-pipeline" };
let ids = process.argv.slice(2);
if (ids[0] === "--list") ids = fs.readFileSync(ids[1], "utf8").split(/\s+/).map(s => s.replace(/#.*/, "")).filter(Boolean);
const md5 = b => crypto.createHash("md5").update(b).digest("hex");
async function get(url, dest, sum) {
  if (fs.existsSync(dest) && (!sum || md5(fs.readFileSync(dest)) === sum)) return;
  const r = await fetch(url, { headers: H }); if (!r.ok) throw new Error(`${r.status} ${url}`);
  const b = Buffer.from(await r.arrayBuffer()); if (sum && md5(b) !== sum) throw new Error("MD5 " + url);
  fs.mkdirSync(path.dirname(dest), { recursive: true }); fs.writeFileSync(dest, b);
}
let bad = 0;
for (const id of ids) {
  try {
    const f = await (await fetch("https://api.polyhaven.com/files/" + id, { headers: H })).json();
    const dir = path.join(ROOT, id);
    if (f.hdri) { const e = f.hdri["4k"]?.hdr || f.hdri["2k"].hdr; await get(e.url, path.join(dir, id + ".hdr"), e.md5); }
    else for (const m of ["Diffuse", "nor_gl", "Rough", "Displacement", "AO"]) {
      const e = f[m]?.["2k"]?.jpg || f[m]?.["2k"]?.png; if (!e) continue;
      await get(e.url, path.join(dir, `${m}${path.extname(e.url)}`), e.md5);
    }
    console.log("ok", id);
  } catch (e) { bad++; console.log("FAIL", id, e.message); }
}
process.exit(bad ? 1 : 0);
