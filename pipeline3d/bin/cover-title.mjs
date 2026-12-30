// Titled cover in the channel style (white line, gold line). node cover-title.mjs <hero.png> <out.png> "<LINE 1>" "<LINE 2>"
import { createRequire } from "module"; import os from "os"; import path from "path"; import fs from "fs";
const { chromium } = createRequire(path.join(os.homedir(), ".cache/doorlessai/explainer-video/package.json"))("playwright-core");
const [hero, out, l1, l2] = process.argv.slice(2), img = "data:image/png;base64," + fs.readFileSync(hero).toString("base64");
const html = `<link href="https://fonts.googleapis.com/css2?family=Montserrat:ital,wght@1,900&display=block" rel="stylesheet"><style>*{margin:0}body{width:1080px;height:1920px;position:relative;overflow:hidden;background:#000}
img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.s{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.62) 0,rgba(0,0,0,.5) 28%,rgba(0,0,0,0) 40%)}
.t{position:absolute;left:0;right:0;top:255px;font:italic 900 150px/1.02 Montserrat;text-align:center;letter-spacing:-3px;filter:drop-shadow(0 8px 14px rgba(0,0,0,.75))}.t span{display:inline-block;white-space:nowrap;padding:0 .12em;-webkit-background-clip:text;background-clip:text;color:transparent}
.a{background-image:linear-gradient(180deg,#fff 35%,#d3d6e4 85%)}.b{background-image:linear-gradient(180deg,#ffd52e 15%,#ff9200 85%)}</style><img src="${img}"><div class="s"></div><div class="t"><span class="a"></span><br><span class="b"></span></div>`;
const br = await chromium.launch({ executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe" }), p = await br.newPage({ viewport: { width: 1080, height: 1920 } });
await p.setContent(html, { waitUntil: "networkidle" });
const r = await p.evaluate(async ([a, b]) => { await document.fonts.load("italic 900 100px Montserrat"); const w = [["a", a, 130], ["b", b, 180]].map(([c, s, m]) => { const e = document.querySelector("." + c); e.textContent = s; let z = m; e.style.fontSize = z + "px"; while (e.offsetWidth > 960) e.style.fontSize = --z + "px"; return [s, z, e.offsetWidth]; }); return [document.fonts.check("italic 900 100px Montserrat"), w]; }, [l1, l2]);
console.log(JSON.stringify(r)); await p.screenshot({ path: out }); await br.close();
