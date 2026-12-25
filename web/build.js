// Builds web/index.html: one self-contained page (three.js, the circuit data and the
// styles inlined), which is what GitHub Pages serves.
// usage: cd web && npm install && npm run build
import fs from "node:fs";
import * as esbuild from "esbuild";

const here = p => new URL(p, import.meta.url);
const js = await esbuild.build({
  entryPoints: [here("./src/main.js").pathname],
  bundle: true, minify: true, format: "iife", write: false, target: "es2020",
  loader: { ".json": "json" }, legalComments: "none",
});
const code = js.outputFiles[0].text.replace(/<\/script/gi, "<\\/script");
const css = fs.readFileSync(here("./src/style.css"), "utf8");
const page = fs.readFileSync(here("./src/page.html"), "utf8")
  .replace("/*@CSS*/", () => css)
  .replace("/*@JS*/", () => code);
fs.writeFileSync(here("./index.html"), page);
console.log(`wrote web/index.html: ${(page.length / 1024).toFixed(0)} KB`);
