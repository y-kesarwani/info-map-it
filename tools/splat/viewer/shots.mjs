// Draw pictures or a fly-through video of a 3D copy in a hidden Chrome window.
//   node tools/splat/viewer/shots.mjs --ply out/test1/test_1500.ply --poses frames/test1/poses.json --out out/test1/view --views "15;15,2,1,3;5,-2,0,0,20"
//   node tools/splat/viewer/shots.mjs --ply ... --poses ... --video out/test1/fly.mp4 [--seconds 12] [--side 0 --up 0.5 --back 2]
// A view is: position along the camera path, then optional sideways, up, back (in steps of the path) and a turn in degrees.
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { spawn } from 'node:child_process';
import { dirname, extname, join, normalize, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(process.env.SPLAT_DIR || (console.error('Set SPLAT_DIR to the project 3d folder'), process.exit(2)));
const pick = (p) => (p.startsWith('/viewer/') ? [HERE, join(HERE, p.slice(8))] : [ROOT, join(ROOT, p)]);
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const a = process.argv.slice(2), opt = (k, d) => (a.includes('--' + k) ? a[a.indexOf('--' + k) + 1] : d);
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.ply': 'application/octet-stream', '.wasm': 'application/wasm' };
const server = createServer(async (req, res) => {
  try {
    const [base, file] = pick(normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)));
    if (!file.startsWith(base)) throw new Error('outside');
    const body = await readFile(file);
    res.writeHead(200, { 'content-type': TYPES[extname(file).toLowerCase()] || 'application/octet-stream', 'cache-control': 'no-store' });
    res.end(body);
  } catch { if (process.env.DEBUG404) console.error('404:', req.url); res.writeHead(404); res.end('not found'); }
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const W = Number(opt('width', 1280)), H = Number(opt('height', 720));
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, userDataDir: join(ROOT, '.chrome-profile'),
  defaultViewport: { width: W, height: H, deviceScaleFactor: 1 },
  args: ['--hide-scrollbars', '--force-device-scale-factor=1', '--ignore-gpu-blocklist', '--enable-webgl', '--use-angle=metal', '--no-first-run'] });
const page = await browser.newPage();
page.on('pageerror', (e) => console.error('page error:', e.message));
page.on('console', (m) => { if (m.type() === 'error') console.error('console:', m.text().slice(0, 300)); });
await page.goto(`http://127.0.0.1:${server.address().port}/viewer/index.html?still=1&ply=/${opt('ply')}&poses=/${opt('poses')}`, { waitUntil: 'load' });
await page.waitForFunction('window.ready === true || window.failed', { timeout: 180000 });
const failed = await page.evaluate('window.failed');
if (failed) { console.error('viewer failed:', failed); await browser.close(); server.close(); process.exit(1); }
const frames = await page.evaluate('window.frames');
const settle = async (n) => { const d0 = await page.evaluate('window.drawn||0'); await page.waitForFunction(`(window.drawn||0) >= ${d0 + n}`, { timeout: 60000 }); };
if (opt('video')) {
  const secs = Number(opt('seconds', 12)), fps = 30, total = secs * fps, side = Number(opt('side', 0)), up = Number(opt('up', 0)), back = Number(opt('back', 0));
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', join(ROOT, opt('video'))], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let i = 0; i < total; i++) {
    const t = (frames - 1) * i / (total - 1), sway = Math.sin(i / total * Math.PI * 2);
    await page.evaluate(`window.setView(${t}, ${side} + ${sway} * ${Number(opt('sway', 1.5))}, ${up}, ${back}, ${-sway} * ${Number(opt('turn', 8))})`);
    await settle(i === 0 ? 40 : 3);
    ff.stdin.write(await page.screenshot({ type: 'jpeg', quality: 92 }));
  }
  ff.stdin.end(); await new Promise((ok) => ff.on('close', ok));
  console.log('video:', opt('video'), `${total} frames`);
} else {
  const views = opt('views', String(Math.floor(frames / 2))).split(';');
  for (const [n, v] of views.entries()) {
    await page.evaluate(`window.setView(${v})`); await settle(n === 0 ? 40 : 12);
    const file = join(ROOT, `${opt('out', 'out/view')}_${n + 1}.jpg`);
    await page.screenshot({ path: file, type: 'jpeg', quality: 92 }); console.log('picture:', file);
  }
}
await browser.close(); server.close();
