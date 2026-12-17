// End to end: the example pages served by Sticky's review server, driven by a real browser.
//   node --test test/pages.e2e.test.js
// Needs Sticky's server.js (STICKY_DIR=<a Sticky checkout>, else ../sticky next to this repo) and Playwright
// (PLAYWRIGHT_MODULE=<folder with node_modules/playwright-core>, or installed here/globally). Skips without them.
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { execFileSync, execSync } = require('child_process');

const REPO = path.join(__dirname, '..');
const SCRIPTS = path.join(REPO, 'skills', 'hunch', 'scripts');
const PY = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');

const stickyServer = [process.env.STICKY_DIR, path.join(REPO, '..', 'sticky')].filter(Boolean)
  .map((d) => path.join(d, 'extension', 'server.js')).find((f) => fs.existsSync(f));

function loadPlaywright() {
  const bases = [process.env.PLAYWRIGHT_MODULE, process.cwd(), REPO].filter(Boolean);
  try { bases.push(execSync('npm root -g', { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim()); } catch (_) { /* no npm */ }
  for (const base of bases) {
    for (const name of ['playwright-core', 'playwright']) {
      try { return require(require.resolve(name, { paths: [base] })); } catch (_) { /* next */ }
    }
  }
  return null;
}
const pw = loadPlaywright();
const skip = !stickyServer ? 'Sticky server.js not found (set STICKY_DIR)' : !pw ? 'Playwright not installed' : false;

const build = (kind, cfg, out) => execFileSync(PY, [path.join(SCRIPTS, 'make_page.py'), kind, '--config', cfg, '--out', out]);
const result = (file) => execFileSync(PY, [path.join(SCRIPTS, 'result.py'), '--file', file], { encoding: 'utf8' });

async function until(fn, ms = 8000) {
  const t0 = Date.now();
  for (;;) {
    const v = await fn();
    if (v) return v;
    if (Date.now() - t0 > ms) throw new Error('timed out');
    await new Promise((r) => setTimeout(r, 100));
  }
}

test('compare page and reference card save through Sticky, and result.py reads them', { skip, timeout: 120000 }, async (t) => {
  const { start } = require(stickyServer);
  const dir = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), 'hunch e2e ')));
  for (const f of ['plan-card.html', 'poster.png', 'plan-card.compare.json', 'poster.reference.json']) {
    fs.copyFileSync(path.join(REPO, 'examples', f), path.join(dir, f));
  }
  const cmp = path.join(dir, 'plan-card.compare.html'), ref = path.join(dir, 'poster.reference.html');
  build('compare', path.join(dir, 'plan-card.compare.json'), cmp);
  build('reference', path.join(dir, 'poster.reference.json'), ref);

  const srv = await start({ root: dir });
  let browser;
  for (const opts of [{}, { channel: 'chrome' }, { channel: 'msedge' }]) {
    try { browser = await pw.chromium.launch(opts); break; } catch (_) { /* next */ }
  }
  if (!browser) { await srv.close(); return t.skip('no Chromium, Chrome or Edge for Playwright'); }
  try {
    const page = await browser.newPage({ viewport: { width: 1400, height: 900 } });
    const errors = [];
    page.on('pageerror', (e) => errors.push(String(e.message)));

    // ---- compare page: variants are applied in each tile, a pick + slider saves as choice.json
    await page.goto(srv.urlFor(cmp));
    await page.waitForFunction(() => window.__compare && window.__compare.state.ready === window.__compare.config.variants.length);
    const applied = await page.evaluate(() => [...document.querySelectorAll('iframe')].map((f) =>
      getComputedStyle(f.contentDocument.documentElement).getPropertyValue('--elevation').trim()));
    assert.deepStrictEqual(applied, ['0', '0.9', '0', '0']);
    await page.waitForFunction(() => document.getElementById('vtBadge').textContent === 'Connected', null, { timeout: 2000 });
    const tileOverlay = await page.evaluate(() => [...document.querySelectorAll('iframe')].some((f) => f.contentDocument.querySelector('script[data-review-token]')));
    assert.strictEqual(tileOverlay, false, 'headless=1 keeps the note overlay out of the tiles');
    await page.keyboard.press('2');
    // flip view: one variant at a time, arrows step through, the view is kept in the URL hash
    await page.locator('#vFlip').click();
    const visible = () => page.evaluate(() => [...document.querySelectorAll('.tile')].filter((t) => t.offsetParent).map((t) => t.dataset.id));
    assert.deepStrictEqual(await visible(), ['B']);
    await page.keyboard.press('ArrowRight');
    assert.deepStrictEqual(await visible(), ['C']);
    assert.match(await page.evaluate(() => location.hash), /view=flip&v=C/);
    await page.keyboard.press('2');
    await page.locator('#vTiles').click();
    assert.strictEqual((await visible()).length, 4);
    // pin a state, move on, restore it
    await page.locator('#sl---elevation').fill('0.7');
    await page.locator('#pin').click();
    await page.locator('#sl---elevation').fill('0.2');
    await page.locator('.pinchip button').first().click();
    assert.strictEqual(await page.locator('#sl---elevation').inputValue(), '0.7');
    assert.match(await page.locator('#valLine').textContent(), /--elevation: 0\.7/);
    await page.locator('#words').fill('it should lift off the page');
    await page.locator('#use').click();
    const choice = path.join(dir, '.review', 'plan-card.compare', 'choice.json');
    await until(() => fs.existsSync(choice));
    const out = result(cmp);
    assert.match(out, /PICKED: B = Elevation/);
    assert.match(out, /FINE-TUNED: --elevation=0\.7/);
    assert.match(out, /THEIR WORDS: it should lift off the page/);
    assert.match(out, /PIN 1: B = Elevation .*--elevation=0\.7/);

    // ---- reference card: Keep / Avoid save as brief.json
    await page.goto(srv.urlFor(ref));
    await page.waitForSelector('.seg');
    await page.locator('.seg').nth(2).locator('button.keep').click();   // after the 2 Origin terms
    await page.locator('.t.kept .why').fill('it feels engineered');
    await page.locator('.seg').nth(5).locator('button.avoid').click();
    await page.locator('#overall').fill('calm, but it should feel engineered');
    await page.locator('#save').click();
    const brief = path.join(dir, '.review', 'poster.reference', 'brief.json');
    await until(() => fs.existsSync(brief));
    const b = result(ref);
    assert.match(b, /KEEP \(1\): Typography: Tight tracking \(why: it feels engineered\)/);
    assert.match(b, /AVOID \(1\): Typography: Serif display type/);
    assert.match(b, /OVERALL: calm, but it should feel engineered/);
    assert.deepStrictEqual(errors, []);
  } finally {
    await browser.close();
    await srv.close();
    fs.rmSync(dir, { recursive: true, force: true });
  }
});
