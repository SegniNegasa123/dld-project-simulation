// Render every SVG in a folder to a PNG next to it (2x for sharp text).
// usage: node scripts/render_svgs.js docs/breadboard
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const dir = path.resolve(process.argv[2]);
  const b = await chromium.launch();
  const p = await b.newPage({ deviceScaleFactor: 2 });
  for (const f of fs.readdirSync(dir).filter(f => f.endsWith('.svg')).sort()) {
    const svg = fs.readFileSync(path.join(dir, f), 'utf8');
    const [, w, h] = svg.match(/width="(\d+)" height="([\d.]+)"/);
    await p.setViewportSize({ width: +w, height: Math.ceil(+h) });
    await p.setContent(`<html><body style="margin:0">${svg}</body></html>`);
    await p.screenshot({ path: path.join(dir, f.replace('.svg', '.png')), clip: { x: 0, y: 0, width: +w, height: Math.ceil(+h) } });
  }
  await b.close();
})();
