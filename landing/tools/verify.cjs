// Uses the repository's existing Playwright, or an explicitly supplied installation.
const path = require('node:path');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || path.resolve(__dirname, '../../frontend/node_modules/playwright'));
const baseURL = process.env.LANDING_URL || 'http://127.0.0.1:4173/landing/';
const output = process.env.LANDING_REVIEW_DIR || path.resolve(__dirname, '../../.scratch/landing-review');
fs.mkdirSync(output, { recursive: true });
(async () => {
  const browser = await chromium.launch({ headless: true });
  const results = [];
  try {
    // Simulate a returning browser retaining the old unversioned assets.
    // That stylesheet stretched the new expand icon and pushed the preview over the hero.
    const cached = await browser.newPage({ viewport: { width: 1280, height: 900 }, reducedMotion: 'reduce' });
    await cached.route('**/styles.css', route => route.fulfill({ contentType: 'text/css', body: '.window img { width: 100%; aspect-ratio: 16/9; }' }));
    await cached.route('**/main.js', route => route.fulfill({ contentType: 'text/javascript', body: '' }));
    await cached.goto(baseURL);
    await cached.evaluate(() => document.fonts.ready);
    assert.equal(await cached.locator('.zoom-hint img').first().evaluate(node => node.getBoundingClientRect().width), 16, 'Cached release assets must not stretch the expand icon');
    await cached.setViewportSize({ width: 390, height: 900 });
    await cached.getByRole('button', { name: 'Open navigation' }).click();
    assert.equal(await cached.locator('.menu-toggle').getAttribute('aria-expanded'), 'true', 'Current menu script loads despite cached release assets');
    await cached.close();
    for (const width of [320, 375, 390, 430, 768, 1280, 1920]) {
      const page = await browser.newPage({ viewport: { width, height: 900 }, deviceScaleFactor: 1 });
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      page.on('requestfailed', request => errors.push(request.url()));
      page.on('response', response => { if (response.status() >= 400) errors.push(`${response.status()} ${response.url()}`); });
      await page.goto(baseURL);
      await page.evaluate(() => document.fonts.ready);
      await page.evaluate(() => window.scrollTo(0, 900));
      const header = await page.locator('.topbar').boundingBox();
      if (width <= 767) {
        assert.equal(header.y, 0, `Mobile header stays at the top at ${width}`);
        assert.equal(header.width, width, `Mobile header spans the viewport at ${width}`);
      } else {
        assert.ok(header.y < 0, `Desktop logo scrolls with the page at ${width}`);
        assert.equal((await page.locator('.pill').boundingBox()).y, 16, `Desktop navigation stays visible at ${width}`);
        assert.equal((await page.locator('.theme-toggle').boundingBox()).y, 16, `Desktop theme control stays visible at ${width}`);
      }
      for (let y = 0; y < await page.evaluate(() => document.body.scrollHeight); y += 700) { await page.evaluate(value => window.scrollTo(0, value), y); await page.waitForTimeout(70); }
      await page.waitForTimeout(750);
      await page.evaluate(() => window.scrollTo(0, 0));
      const metrics = await page.evaluate(() => ({
        overflow: document.documentElement.scrollWidth > innerWidth,
        brokenImages: [...document.images].filter(image => !image.classList.contains('viewer-image') && (!image.complete || !image.naturalWidth)).length,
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
      assert.equal(await page.getByRole('link', { name: 'Download for Windows' }).count(), 1, 'Only one download action');
      assert.equal(await page.locator('#contact a').count(), 1, 'Contact has one email action');
      assert.equal((await page.locator('body').innerText()).includes('muhammadibrahimshoeb@gmail.com'), false);
      assert.equal((await page.locator('body').innerText()).includes('\u2014'), false, 'No em dashes');
      assert.equal(await page.locator('#documentation .docs-grid > a').count(), 2);
      assert.equal(await page.locator('a[href*="WEB_PREVIEW_DEPLOYMENT"]').count(), 0);
      assert.equal(await page.locator('.web-action img').getAttribute('src'), './assets/globe.svg');
      assert.equal(await page.locator('.footer-links img').count(), 4);
      assert.equal(await page.locator('.menu-number, .menu-caption, .step, .detail-list li > span').count(), 0, 'No decorative numbering or menu label');
      assert.equal(await page.locator('.hero-intro br, .system-title .caption, #features > .caption').count(), 0, 'Natural hero wrapping and no redundant labels');
      assert.equal(await page.locator('.detail-list').evaluate(node => node.tagName), 'UL', 'Capabilities are unordered');
      const clearance = await page.evaluate(() => document.querySelector('.window').getBoundingClientRect().top - document.querySelector('.hero-intro').getBoundingClientRect().bottom);
      assert.ok(clearance >= 12, `Hero screenshot covers calls to action at ${width}: ${clearance}`);
      const icons = await page.locator('img.feature-symbol').evaluateAll(nodes => nodes.map(node => ({ width: node.getBoundingClientRect().width, height: node.getBoundingClientRect().height })));
      assert.equal(icons.length, 4);
      assert.ok(icons.every(icon => icon.width === 24 && icon.height === 24), 'Reference icons must retain 24px geometry');
      assert.match(await page.getByRole('link', { name: 'Download for Windows' }).getAttribute('href'), /v1.0.2\/MyHR-setup.exe$/);
      assert.equal(await page.getByRole('link', { name: 'Use web version' }).getAttribute('href'), 'https://project-lw3ef.vercel.app/login');
      if (width <= 767) {
          const preview = page.locator('.dashboard-viewport');
          assert.ok(await preview.evaluate(node => node.scrollWidth > node.clientWidth), 'Mobile screenshot remains large and horizontally explorable');
          await preview.evaluate(node => { node.scrollLeft = 100; });
          assert.ok(await preview.evaluate(node => node.scrollLeft > 0), 'Screenshot supports native horizontal scrolling');
          await preview.evaluate(node => { node.scrollLeft = 0; });
        const web = await page.locator('.web-action').boundingBox();
        const download = await page.locator('.download-action').boundingBox();
        assert.ok(web.y < download.y, 'Web version comes first on mobile');
        const webIcon = await page.locator('.web-action img').boundingBox();
        const downloadIcon = await page.locator('.download-action img').boundingBox();
        assert.equal(webIcon.x, downloadIcon.x, 'Action icons use the same column');
        assert.ok(web.height <= 47 && download.height <= 47, 'Compact mobile actions');
        if (await page.evaluate(() => CSS.supports('animation-timeline: view()'))) {
          const timeline = await page.locator('.window').evaluate(node => getComputedStyle(node).animationTimeline);
          assert.match(timeline, /view\(/, 'Mobile product movement uses a native CSS timeline');
        }
        const toggle = page.locator('.menu-toggle');
        const toggleBounds = await toggle.boundingBox();
        assert.equal(toggleBounds.width, toggleBounds.height, 'Menu control is circular');
        assert.equal((await toggle.innerText()).trim(), '', 'No visible Menu label');
        await toggle.click();
        assert.equal(await toggle.getAttribute('aria-expanded'), 'true');
        await page.waitForTimeout(260);
        await page.screenshot({ path: path.join(output, `menu-${width}.png`) });
        await page.keyboard.press('Escape');
        assert.equal(await toggle.getAttribute('aria-expanded'), 'false');
        await page.waitForTimeout(200);
        assert.equal(await page.locator('#mobile-nav').evaluate(node => node.hidden && node.inert), true);
        await toggle.click();
        await page.locator('#mobile-nav').getByRole('link', { name: 'Features' }).click();
        assert.equal(await toggle.getAttribute('aria-expanded'), 'false');
        await page.waitForTimeout(200);
        await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
      }
      const screenshotLink = page.getByRole('link', { name: 'Enlarge Peter Ahmed performance screenshot' });
      await screenshotLink.click();
      assert.equal(await page.locator('.image-viewer').evaluate(node => node.open), true);
      await page.locator('.viewer-image').evaluate(image => image.decode());
      assert.match(await page.locator('.viewer-image').getAttribute('src'), /performance.png$/);
      const instructions = await page.locator('.viewer-note').innerText();
      assert.equal(instructions.includes('Escape'), width > 767, 'Viewer instructions match the device');
      if (width <= 767) assert.equal(await page.locator('.viewer-scroll').evaluate(node => node.scrollWidth > node.clientWidth), true);
      if (width <= 767) await page.getByRole('button', { name: 'Close screenshot' }).click();
      else await page.keyboard.press('Escape');
      assert.equal(await page.locator('.image-viewer').evaluate(node => node.open), false);
      await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
      await page.mouse.move(0, 0);
      await page.waitForTimeout(800);
      assert.equal(await page.locator('.window').evaluate(node => getComputedStyle(node).opacity), '1');
      assert.equal(await page.locator('.web-action').evaluate(node => getComputedStyle(node).backgroundColor), 'rgb(159, 232, 112)');
      await page.screenshot({ path: path.join(output, `landing-${width}.png`), fullPage: true, animations: 'disabled' });
      await page.screenshot({ path: path.join(output, `hero-${width}.png`), animations: 'disabled' });
      if ([390, 768, 1280].includes(width)) {
        for (const section of ['#architecture', '#documentation', '#contact']) {
          await page.locator(section).scrollIntoViewIfNeeded();
          await page.screenshot({ path: path.join(output, `${section.slice(1)}-${width}.png`), animations: 'disabled' });
        }
      }
      results.push({ width, ...metrics });
      await page.close();
    }
    const edges = await browser.newPage();
    await edges.goto(baseURL);
    await edges.evaluate(() => document.fonts.ready);
    for (const width of [601, 767, 900, 1050, 1051]) {
      await edges.setViewportSize({ width, height: 900 });
      await edges.waitForTimeout(900);
      const geometry = await edges.evaluate(() => ({
        clearance: document.querySelector('.window').getBoundingClientRect().top - document.querySelector('.hero-intro').getBoundingClientRect().bottom,
        navGap: innerWidth < 768 ? 12 : document.querySelector('.pill').getBoundingClientRect().left - document.querySelector('.topbar .wordmark').getBoundingClientRect().right,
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
    assert.equal(await reduced.locator('html').evaluate(node => node.classList.contains('scroll-motion')), false);
    await reduced.close();
    const noJS = await browser.newPage({ javaScriptEnabled: false });
    await noJS.goto(baseURL);
    assert.equal(await noJS.locator('#contact').evaluate(node => getComputedStyle(node).opacity), '1');
    await noJS.close();
    const tablet = await browser.newPage({ viewport: { width: 820, height: 1180 }, hasTouch: true, isMobile: true });
    await tablet.goto(baseURL);
    await tablet.getByRole('link', { name: 'Enlarge dashboard screenshot' }).click();
    assert.match(await tablet.locator('.viewer-note').innerText(), /Swipe/);
    assert.doesNotMatch(await tablet.locator('.viewer-note').innerText(), /Escape/);
    await tablet.getByRole('button', { name: 'Close screenshot' }).click();
    assert.equal(await tablet.locator('.image-viewer').evaluate(node => node.open), false);
    await tablet.close();
    const motion = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    await motion.goto(baseURL);
    await motion.evaluate(() => document.fonts.ready);
    await motion.waitForTimeout(800);
    const first = await motion.locator('.hero-stage').evaluate(node => node.style.getPropertyValue('--hero-shift'));
    await motion.evaluate(() => window.scrollTo({ top: 250, behavior: 'instant' }));
    await motion.waitForTimeout(100);
    const second = await motion.locator('.hero-stage').evaluate(node => node.style.getPropertyValue('--hero-shift'));
    assert.notEqual(first, second, 'Desktop parallax follows native scrolling');
    assert.ok(Math.abs(parseFloat(second)) <= 14, 'Parallax stays within 14px');
    assert.equal(await motion.locator('.performance-shot').evaluate(node => getComputedStyle(node).position), 'sticky');
    assert.equal(await motion.locator('#contact .button').evaluate(node => getComputedStyle(node, '::before').animationName), 'contact-glow-drift');
    assert.equal(await motion.locator('.sun-icon').evaluate(node => getComputedStyle(node).opacity), '1');
    await motion.getByRole('button', { name: 'Use dark theme' }).click();
    const sunExit = await motion.locator('.sun-icon').evaluate(node => node.getAnimations()[0]?.effect.getKeyframes().at(-1).transform);
    assert.equal(sunExit, 'rotate(90deg) scale(0.55)', 'Sun exits clockwise inside the stationary button');
    await motion.emulateMedia({ reducedMotion: 'reduce' });
    // The browser dispatches matchMedia change events asynchronously.
    await motion.waitForFunction(() => !document.documentElement.classList.contains('scroll-motion'));
    assert.equal(await motion.locator('html').evaluate(node => node.classList.contains('scroll-motion')), false);
    assert.equal(await motion.locator('#contact .button').evaluate(node => getComputedStyle(node, '::before').animationName), 'none');
    await motion.close();
    const themeContext = await browser.newContext({ viewport: { width: 1280, height: 900 }, reducedMotion: 'reduce' });
    const themed = await themeContext.newPage();
    await themed.goto(baseURL);
    assert.equal(await themed.getByRole('button', { name: 'Use dark theme' }).count(), 1);
    assert.equal(await themed.getByRole('button', { name: 'Back to top' }).isHidden(), true);
    assert.equal(await themed.locator('.back-to-top').evaluate(node => getComputedStyle(node).borderWidth), '0px', 'Back to top has no dark border in light mode');
    await themed.getByRole('button', { name: 'Use dark theme' }).click();
    assert.equal(await themed.locator('html').getAttribute('data-theme'), 'dark');
    assert.equal(await themed.locator('.moon-icon').evaluate(node => getComputedStyle(node).opacity), '1');
    assert.equal(await themed.locator('.moon-icon').evaluate(node => node.getAnimations().length), 0, 'Reduced motion switches icons without animation');
    await themed.reload();
    assert.equal(await themed.locator('html').getAttribute('data-theme'), 'dark', 'Dark theme survives reload');
    assert.equal(await themed.getByRole('button', { name: 'Use light theme' }).count(), 1);
    await themed.evaluate(() => window.scrollTo(0, 900));
    await themed.getByRole('button', { name: 'Back to top' }).waitFor({ state: 'visible' });
    await themed.getByRole('button', { name: 'Back to top' }).click();
    assert.equal(await themed.evaluate(() => scrollY), 0);
    await themed.locator('footer').scrollIntoViewIfNeeded();
    await themed.getByRole('button', { name: 'Back to top' }).waitFor({ state: 'hidden' });
    assert.equal(await themed.locator('footer .wordmark').getAttribute('href'), '#', 'Footer wordmark returns to the top');
    await themed.setViewportSize({ width: 390, height: 900 });
    assert.equal(await themed.getByRole('button', { name: 'Back to top' }).isHidden(), true);
    await themed.getByRole('button', { name: 'Open navigation' }).click();
    assert.equal(await themed.locator('#mobile-nav').isVisible(), true);
    await themed.getByRole('button', { name: 'Use light theme' }).click();
    assert.equal(await themed.locator('html').getAttribute('data-theme'), null);
    await themeContext.close();
    fs.writeFileSync(path.join(output, 'verification.json'), JSON.stringify({ results, reducedMotion: 'passed', noJavaScriptContent: 'passed', screenshotViewer: 'passed', desktopMotion: 'passed', themeAndBackToTop: 'passed' }, null, 2));
    console.log(JSON.stringify(results, null, 2));
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
