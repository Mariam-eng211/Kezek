// Render the drone layer of the hero image: node tools/hero/render.js out.png [query]
// Needs Playwright with Chromium (pre-installed in the dev container; not needed to run the app).
const path = require('path');
const fs = require('fs');
let chromium;
try { ({ chromium } = require('playwright')); } catch (e) { ({ chromium } = require('/opt/node-tools/node_modules/playwright')); }

(async () => {
  const out = process.argv[2] || 'drone_layer.png';
  const query = process.argv[3] || '';
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 400, height: 300 } });
  page.on('pageerror', e => console.error('page error:', e.message));
  await page.goto('file://' + path.join(__dirname, 'drone_render.html') + (query ? '?' + query : ''));
  await page.waitForFunction(() => window.__png, null, { timeout: 300000 });
  const data = await page.evaluate(() => window.__png);
  fs.writeFileSync(out, Buffer.from(data.split(',')[1], 'base64'));
  await browser.close();
  console.log('wrote', out);
})();
