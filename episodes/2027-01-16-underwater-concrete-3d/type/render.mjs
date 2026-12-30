// node type/render.mjs frames <outDir> <workers>   |   node type/render.mjs snap <outDir> f1,f2,...
import { createRequire } from "module"; import os from "os"; import path from "path"; import fs from "fs"; import { fileURLToPath, pathToFileURL } from "url";
const { chromium } = createRequire(path.join(os.homedir(), ".cache/doorlessai/explainer-video/package.json"))("playwright-core");
const here = path.dirname(fileURLToPath(import.meta.url)), [mode, out, arg] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const br = await chromium.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe", args: ["--disable-gpu"] });
const open = async () => { const p = await br.newPage({ viewport: { width: 1080, height: 1920 } }); p.on("pageerror", e => console.log("PAGE", e.message)); await p.goto(pathToFileURL(path.join(here, "index.html")).href); await p.waitForFunction("window.ready"); return p; };
const p0 = await open(), N = await p0.evaluate("DATA.frames"); console.log("outside safe box:", await p0.evaluate("report()"));
const list = mode === "snap" ? arg.split(",").map(Number) : [...Array(N).keys()], n = mode === "snap" ? 1 : +(arg || 4); let done = 0; const t0 = Date.now();
await Promise.all([...Array(n).keys()].map(async k => { const p = k ? await open() : p0; const a = Math.floor(list.length * k / n), b = Math.floor(list.length * (k + 1) / n);
  for (const f of list.slice(a, b)) { await p.evaluate(`seek(${f})`); await p.screenshot({ path: path.join(out, `t_${String(f + 1).padStart(4, "0")}.png`), omitBackground: true }); done++; } }));
console.log(done, "frames", ((Date.now() - t0) / 1000).toFixed(0) + "s"); await br.close();
