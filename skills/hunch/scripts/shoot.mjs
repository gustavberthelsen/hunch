#!/usr/bin/env node
/**
 * shoot.mjs: screenshot a Hunch page before showing it, so Claude can check that compare variants are
 * visibly different and that nothing is broken.
 *
 *   node shoot.mjs --file <page.html> [--viewport 1600x1000] [--wait 1500] [--out shot.png] [--full]
 *
 * Serves the page's folder on a throwaway 127.0.0.1 server (read-only, GET only), so compare tiles are
 * same-origin and can set their variants, which a file:// page can't. Waits --wait ms after load (WebGL
 * pages need a moment), writes the PNG and prints JSON: { shot, errors } with any console errors.
 *
 * Needs Playwright (playwright-core or playwright) and a Chromium-based browser. If either is missing it
 * exits with code 3 and prints how to install them; the screenshot check is optional for the skill.
 */
import { createRequire } from 'node:module';
import { execSync } from 'node:child_process';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import fs from 'node:fs';

const INSTALL_HINT = 'Install once with:  npm install -g playwright-core  &&  npx playwright install chromium-headless-shell\n' +
  '(or set PLAYWRIGHT_MODULE to a folder that contains node_modules/playwright-core). Google Chrome or Edge also works as the browser.';
const TYPES = { '.html': 'text/html; charset=utf-8', '.htm': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript',
  '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
  '.webp': 'image/webp', '.gif': 'image/gif', '.avif': 'image/avif', '.woff2': 'font/woff2', '.woff': 'font/woff', '.glb': 'model/gltf-binary',
  '.hdr': 'application/octet-stream', '.wasm': 'application/wasm' };

const args = { viewport: '1600x1000', wait: 1500, full: false };
for (let i = 2; i < process.argv.length; i++) {
  const k = process.argv[i];
  if (k === '--file') args.file = process.argv[++i];
  else if (k === '--viewport') args.viewport = process.argv[++i];
  else if (k === '--wait') args.wait = parseInt(process.argv[++i], 10) || 0;
  else if (k === '--out') args.out = process.argv[++i];
  else if (k === '--full') args.full = true;
  else if (k === '--help' || k === '-h') args.help = true;
  else { console.error('Unknown arg: ' + k); process.exit(2); }
}
if (args.help || !args.file) {
  console.log('Usage: node shoot.mjs --file <page.html> [--viewport 1600x1000] [--wait 1500] [--out shot.png] [--full]');
  process.exit(args.file ? 0 : 1);
}

function fail(msg, code = 1) {
  console.log(JSON.stringify({ error: msg }));
  console.error(msg);
  process.exit(code);
}

function loadPlaywright() {
  const bases = [process.env.PLAYWRIGHT_MODULE, process.cwd()].filter(Boolean);
  try { bases.push(execSync('npm root -g', { stdio: ['ignore', 'pipe', 'ignore'], timeout: 8000 }).toString().trim()); } catch (_) { /* no npm */ }
  for (const base of bases) {
    const req = createRequire(path.join(base, base.endsWith('node_modules') ? '' : 'node_modules', 'x.js'));
    for (const name of ['playwright-core', 'playwright']) {
      try { return req(name); } catch (_) { /* next */ }
    }
  }
  return null;
}

async function launch(chromium) {
  const tries = [process.env.PWCHROME ? { executablePath: process.env.PWCHROME } : null, {}, { channel: 'chrome' }, { channel: 'msedge' }].filter(Boolean);
  let last;
  for (const t of tries) {
    try { return await chromium.launch({ headless: true, ...t }); } catch (e) { last = e; }
  }
  throw last;
}

// Read-only static server for one folder
function serve(root) {
  const server = http.createServer((req, res) => {
    let rel;
    try { rel = decodeURIComponent(new URL(req.url, 'http://x').pathname); } catch (_) { rel = ''; }
    const full = path.resolve(root, '.' + path.posix.normalize('/' + rel));
    const inside = full === root || full.startsWith(root + path.sep);
    if (req.method !== 'GET' || !inside || !fs.existsSync(full) || !fs.statSync(full).isFile()) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { 'Content-Type': TYPES[path.extname(full).toLowerCase()] || 'application/octet-stream', 'Cache-Control': 'no-store' });
    fs.createReadStream(full).pipe(res);
  });
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve(server)));
}

const file = path.resolve(args.file);
if (!fs.existsSync(file)) fail('No such file: ' + file);
const [w, h] = args.viewport.split('x').map((n) => parseInt(n, 10));
if (!w || !h) fail('--viewport is WIDTHxHEIGHT, e.g. 1600x1000');
const out = path.resolve(args.out || path.join(os.tmpdir(), path.basename(file).replace(/\.[^.]+$/, '') + `-${w}x${h}.png`));

const pw = loadPlaywright();
if (!pw) fail('Playwright not found. ' + INSTALL_HINT, 3);
let browser;
try { browser = await launch(pw.chromium); } catch (e) { fail('No browser for Playwright (' + String(e.message).split('\n')[0] + '). ' + INSTALL_HINT, 3); }

const root = fs.realpathSync(path.dirname(file));
const server = await serve(root);
const errors = [];
try {
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push(String(e.message || e)));
  const url = `http://127.0.0.1:${server.address().port}/` + encodeURIComponent(path.basename(file));
  await page.goto(url, { waitUntil: 'load' });
  await page.waitForTimeout(args.wait);
  fs.mkdirSync(path.dirname(out), { recursive: true });
  await page.screenshot({ path: out, fullPage: args.full });
} catch (e) {
  errors.push('shoot: ' + e.message);
} finally {
  await browser.close();
  server.close();
}
console.log(JSON.stringify({ shot: fs.existsSync(out) ? out : null, errors }, null, 1));
