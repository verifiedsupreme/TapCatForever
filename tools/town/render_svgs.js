// Renders SVG files to transparent PNGs, each at the size given in a job list.
// usage: node tools/town/render_svgs.js <jobs.json>   jobs: [{ "svg": path, "png": path, "w": px, "h": px }]
const fs = require("fs");
const { chromium } = require("playwright");
(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 256, height: 256 } });
  for (const j of jobs) {
    await page.setViewportSize({ width: j.w, height: j.h });
    let svg = fs.readFileSync(j.svg, "utf8").replace("<svg ", `<svg width="${j.w}" height="${j.h}" `);
    await page.setContent(`<html><body style="margin:0;background:transparent">${svg}</body></html>`);
    await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
    await page.screenshot({ path: j.png, omitBackground: true, clip: { x: 0, y: 0, width: j.w, height: j.h } });
  }
  await browser.close();
})();
