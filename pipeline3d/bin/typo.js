// Typography rotation (Rizky, 7 Dec 2026: Poppins on every video got boring).
//   node typo.js <episode dir>   -> writes <ep>/timeline.typo.js with the style's fonts, prints the style name
// Style = <ep>/typo.txt (doc | blueprint | round | poppins) if present, else rotates by episode slug.
const fs = require("fs"), path = require("path");
const STYLES = {
  doc:       { d: ["Bebas Neue", "Regular"],    b: ["Barlow Condensed", "Bold"], td: 30,  tb: 40, kd: 1.3, kb: 1.15 },
  blueprint: { d: ["Archivo Black", "Regular"], b: ["Space Mono", "Bold"],       td: -20, tb: 0, kd: 1, kb: 0.95 },
  round:     { d: ["Lilita One", "Regular"],    b: ["Barlow", "Bold"],           td: 0,   tb: 20, kd: 1.1, kb: 1.05 },
  poppins:   { d: ["Poppins", "ExtraBold"],     b: ["Poppins", "ExtraBold"],     td: -10, tb: 20 },
};
const ep = path.resolve(process.argv[2]);
const slug = path.basename(ep).split("-").slice(3).join("-");
const pick = fs.existsSync(path.join(ep, "typo.txt")) ? fs.readFileSync(path.join(ep, "typo.txt"), "utf8").trim() : null;
const rot = ["blueprint", "round"];   // doc dropped (Rizky 7 Dec: not a fan)
const q = fs.readFileSync(path.join(__dirname, "../../state/queue-3d.md"), "utf8").split(/\r?\n/).filter(l => /^\| 3d-/.test(l));
const qi = q.findIndex(l => l.includes(`| ${slug} |`));   // alternate along the queue so neighbours differ
const name = STYLES[pick] ? pick : rot[(qi < 0 ? [...slug].reduce((a, c) => a + c.charCodeAt(0), 0) : qi) % rot.length];
const s = STYLES[name];
let src = fs.readFileSync(path.join(ep, "timeline.js"), "utf8");
const line = /const DISPLAY = \{[^}]*\}, BODY = \{[^}]*\};/;
if (!line.test(src)) { console.log("poppins"); fs.writeFileSync(path.join(ep, "timeline.typo.js"), src); process.exit(0); }
src = src.replace(line, `const DISPLAY = { fontFamily: "${s.d[0]}", fontStyle: "${s.d[1]}" }, BODY = { fontFamily: "${s.b[0]}", fontStyle: "${s.b[1]}" };`)
         .replace("(font === DISPLAY ? -10 : 20)", `(font === DISPLAY ? ${s.td} : ${s.tb})`)
         .replace("fontSize: size,", `fontSize: Math.round(size * (font === DISPLAY ? ${s.kd || 1} : ${s.kb || 1})),`);
fs.writeFileSync(path.join(ep, "timeline.typo.js"), src);
console.log(name);
