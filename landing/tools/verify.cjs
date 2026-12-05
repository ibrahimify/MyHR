// Uses the repository's existing Playwright, or an explicitly supplied installation.
const path = require('node:path');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || path.resolve(__dirname, '../../frontend/node_modules/playwright'));
const baseURL = process.env.LANDING_URL || 'http://127.0.0.1:4173/landing/';
const output = path.resolve(__dirname, '../../.scratch/landing-review');
fs.mkdirSync(output, { recursive: true });
(async () => {
  const browser = await chromium.launch({ headless: true });
  const results = [];
  try {
    for (const width of [320, 375, 768, 1280, 1920]) {
      const page = await browser.newPage({ viewport: { width, height: 900 }, deviceScaleFactor: 1 });
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      page.on('requestfailed', request => errors.push(request.url()));
      page.on('response', response => { if (response.status() >= 400) errors.push(`${response.status()} ${response.url()}`); });
      await page.goto(baseURL);
      await page.evaluate(() => document.fonts.ready);
      for (let y = 0; y < await page.evaluate(() => document.body.scrollHeight); y += 700) { await page.evaluate(value => window.scrollTo(0, value), y); await page.waitForTimeout(70); }
      await page.waitForTimeout(750);
      await page.evaluate(() => window.scrollTo(0, 0));
      const metrics = await page.evaluate(() => ({
        overflow: document.documentElement.scrollWidth > innerWidth,
        brokenImages: [...document.images].filter(image => !image.complete || !image.naturalWidth).length,
        fonts: ['Crimson Text', 'DM Sans', 'Roboto Mono'].every(font => document.fonts.check(`16px "${font}"`)),
        heroFont: getComputedStyle(document.querySelector('h1')).fontFamily,
        heroSize: getComputedStyle(document.querySelector('h1')).fontSize,
        hiddenContent: [...document.querySelectorAll('.reveal')].filter(node => getComputedStyle(node).opacity === '0').length,
      }));
      assert.equal(metrics.overflow, false, `Overflow at ${width}`);
      assert.equal(metrics.brokenImages, 0);
      assert.equal(metrics.fonts, true);
      assert.equal(metrics.hiddenContent, 0);
      assert.deepEqual(errors, []);
      const clearance = await page.evaluate(() => document.querySelector('.window').getBoundingClientRect().top - document.querySelector('.hero-intro').getBoundingClientRect().bottom);
      assert.ok(clearance >= 12, `Hero screenshot covers calls to action at ${width}: ${clearance}`);
      const icons = await page.locator('img.feature-symbol').evaluateAll(nodes => nodes.map(node => ({ width: node.getBoundingClientRect().width, height: node.getBoundingClientRect().height })));
      assert.equal(icons.length, 4);
      assert.ok(icons.every(icon => icon.width === 24 && icon.height === 24), 'Reference icons must retain 24px geometry');
      assert.match(await page.getByRole('link', { name: 'Download Setup' }).last().getAttribute('href'), /v1.0.2\/MyHR-setup.exe$/);
      assert.equal(await page.getByRole('link', { name: 'Use web version' }).getAttribute('href'), 'https://project-lw3ef.vercel.app/login');
      if (width <= 600) {
        const toggle = page.getByRole('button', { name: 'Menu' });
        await toggle.click();
        assert.equal(await toggle.getAttribute('aria-expanded'), 'true');
        await page.keyboard.press('Escape');
        assert.equal(await toggle.getAttribute('aria-expanded'), 'false');
        await toggle.click();
        await page.locator('#mobile-nav').getByRole('link', { name: 'Features' }).click();
        assert.equal(await toggle.getAttribute('aria-expanded'), 'false');
        await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
      }
      await page.screenshot({ path: path.join(output, `landing-${width}.png`), fullPage: true });
      results.push({ width, ...metrics });
      await page.close();
    }
    const edges = await browser.newPage();
    await edges.goto(baseURL);
    await edges.evaluate(() => document.fonts.ready);
    for (const width of [601, 900, 1050, 1051]) {
      await edges.setViewportSize({ width, height: 900 });
      await edges.waitForTimeout(900);
      const geometry = await edges.evaluate(() => ({
        clearance: document.querySelector('.window').getBoundingClientRect().top - document.querySelector('.hero-intro').getBoundingClientRect().bottom,
        navGap: document.querySelector('.pill').getBoundingClientRect().left - document.querySelector('.topbar .wordmark').getBoundingClientRect().right,
        overflow: document.documentElement.scrollWidth > innerWidth,
      }));
      assert.ok(geometry.clearance >= 12, `Hero overlap at breakpoint ${width}`);
      assert.ok(geometry.navGap >= 12, `Navigation overlap at breakpoint ${width}`);
      assert.equal(geometry.overflow, false);
    }
    await edges.close();
    const reduced = await browser.newPage({ reducedMotion: 'reduce' });
    await reduced.goto(baseURL);
    assert.equal(await reduced.locator('.window').evaluate(node => getComputedStyle(node).animationName), 'none');
    await reduced.close();
    const noJS = await browser.newPage({ javaScriptEnabled: false });
    await noJS.goto(baseURL);
    assert.equal(await noJS.locator('#contact').evaluate(node => getComputedStyle(node).opacity), '1');
    await noJS.close();
    fs.writeFileSync(path.join(output, 'verification.json'), JSON.stringify({ results, reducedMotion: 'passed', noJavaScriptContent: 'passed' }, null, 2));
    console.log(JSON.stringify(results, null, 2));
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
