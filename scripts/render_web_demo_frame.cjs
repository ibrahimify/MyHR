// Render presentation chrome only. Application pixels come from the real capture.
const { createRequire } = require('node:module');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const root = path.resolve(__dirname, '..');
const { chromium } = createRequire(path.join(root, 'frontend/package.json'))('playwright');
(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 896 } });
    await page.goto(pathToFileURL(path.join(__dirname, 'web_demo_frame.html')).href);
    await page.screenshot({path: path.join(root, '.scratch/web-demo/browser-frame.png')});
  } finally { await browser.close(); }
})().catch(error => { console.error(error.message); process.exitCode = 1; });
