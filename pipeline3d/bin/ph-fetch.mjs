// Fetch Poly Haven (CC0) assets by id into pipeline3d/assets/polyhaven/<id>/ (cached, MD5-checked).
//   node bin/ph-fetch.mjs <id> [acg_<AmbientCGId>] ...  (acg_ = ambientCG CC0, e.g. acg_Concrete034)
//        or      node bin/ph-fetch.mjs --list <episode>/polyhaven.txt
// Textures: 2k JPG Diffuse, nor_gl, Rough, Displacement (+ AO if present). HDRIs: 4k .hdr.
import fs from "fs"; import path from "path"; import crypto from "crypto"; import { execFileSync } from "child_process"; import { fileURLToPath } from "url";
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
    const dir = path.join(ROOT, id);
    if (id.startsWith("acg_")) {          // ambientCG: zip -> same file names as Poly Haven, so fx.pbr works unchanged
      if (fs.existsSync(path.join(dir, "Diffuse.jpg"))) { console.log("ok", id); continue; }
      const a = id.slice(4), zip = path.join(ROOT, a + ".zip");
      await get(`https://ambientcg.com/get?file=${a}_2K-JPG.zip`, zip);
      execFileSync("python", ["-c", "import sys,zipfile;zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])", zip, dir]);
      const map = { Color: "Diffuse", NormalGL: "nor_gl", Roughness: "Rough", Displacement: "Displacement", AmbientOcclusion: "AO" };
      for (const f of fs.readdirSync(dir)) {
        const k = Object.keys(map).find(k => f.endsWith(`_${k}.jpg`));
        if (k) fs.renameSync(path.join(dir, f), path.join(dir, map[k] + ".jpg")); else fs.rmSync(path.join(dir, f), { recursive: true });
      }
      fs.rmSync(zip); if (!fs.existsSync(path.join(dir, "Diffuse.jpg"))) throw new Error("no Color map");
      console.log("ok", id); continue;
    }
    const f = await (await fetch("https://api.polyhaven.com/files/" + id, { headers: H })).json();
    if (f.hdri) { const e = f.hdri["4k"]?.hdr || f.hdri["2k"].hdr; await get(e.url, path.join(dir, id + ".hdr"), e.md5); }
    else for (const m of ["Diffuse", "nor_gl", "Rough", "Displacement", "AO"]) {
      const e = f[m]?.["2k"]?.jpg || f[m]?.["2k"]?.png; if (!e) continue;
      await get(e.url, path.join(dir, `${m}${path.extname(e.url)}`), e.md5);
    }
    console.log("ok", id);
  } catch (e) { bad++; console.log("FAIL", id, e.message); }
}
process.exit(bad ? 1 : 0);
