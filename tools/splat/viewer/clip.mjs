// Render one 3D clip for the story video as numbered pictures (no sound), plus meta.json.
//   node tools/splat/viewer/clip.mjs --name front1 --outdir /abs/dir --frames 240 [--from 0.1 --to 0.9] [--width 1920 --height 1080]
//        [--side 0 --up 0 --back 0 --yaw 0] [--sway 0 --turn 0] [--smooth 3]
// --from/--to: where on the camera path to start and stop, as a part of the whole path (0 = first frame, 1 = last).
// The move speeds up gently at the start and slows down at the end. meta.json lists, per picture, the place on the path
// (t, in frames of the copy), so the video page can put the dot on the small corner map (with out/NAME/georef.json).
import { createServer } from 'node:http';
import { readFile, mkdir, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { dirname, extname, join, normalize, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(process.env.SPLAT_DIR || (console.error('Set SPLAT_DIR to the project 3d folder'), process.exit(2)));
const pick = (p) => (p.startsWith('/viewer/') ? [HERE, join(HERE, p.slice(8))] : [ROOT, join(ROOT, p)]);
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const a = process.argv.slice(2), opt = (k, d) => (a.includes('--' + k) ? a[a.indexOf('--' + k) + 1] : d);
const name = opt('name'), outdir = resolve(opt('outdir')), N = Number(opt('frames', 150));
const ply = `out/${name}/${name}_15000.ply`;
const poses = existsSync(join(ROOT, `frames/${name}/undist/poses.json`)) ? `frames/${name}/undist/poses.json` : `frames/${name}/poses.json`;
const W = Number(opt('width', 1920)), H = Number(opt('height', 1080));
const f0 = Number(opt('from', 0)), f1 = Number(opt('to', 1));
const side = Number(opt('side', 0)), up = Number(opt('up', 0)), back = Number(opt('back', 0)), yaw = Number(opt('yaw', 0));
const sway = Number(opt('sway', 0)), turn = Number(opt('turn', 0)), smooth = Number(opt('smooth', 3));

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.ply': 'application/octet-stream', '.wasm': 'application/wasm' };
const server = createServer(async (req, res) => {
  try {
    const [base, file] = pick(normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)));
    if (!file.startsWith(base)) throw new Error('outside');
    const body = await readFile(file);
    res.writeHead(200, { 'content-type': TYPES[extname(file).toLowerCase()] || 'application/octet-stream', 'cache-control': 'no-store' });
    res.end(body);
  } catch { res.writeHead(404); res.end('not found'); }
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, userDataDir: join(ROOT, '.chrome-profile-clip'),
  defaultViewport: { width: W, height: H, deviceScaleFactor: 1 },
  args: ['--hide-scrollbars', '--force-device-scale-factor=1', '--ignore-gpu-blocklist', '--enable-webgl', '--use-angle=metal', '--no-first-run'] });
const page = await browser.newPage();
page.on('pageerror', (e) => console.error('page error:', e.message));
await page.goto(`http://127.0.0.1:${server.address().port}/viewer/index.html?still=1&smooth=${smooth}&ply=/${ply}&poses=/${poses}`, { waitUntil: 'load' });
await page.waitForFunction('window.ready === true || window.failed', { timeout: 180000 });
const failed = await page.evaluate('window.failed');
if (failed) { console.error('viewer failed:', failed); await browser.close(); server.close(); process.exit(1); }
const frames = await page.evaluate('window.frames');
const settle = async (n) => { const d0 = await page.evaluate('window.drawn||0'); await page.waitForFunction(`(window.drawn||0) >= ${d0 + n}`, { timeout: 60000 }); };
const ease = (k) => (k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2);   // gentle start and stop
await mkdir(outdir, { recursive: true });
const meta = { name, frames: N, width: W, height: H, copy_frames: frames, t: [] };
for (let i = 0; i < N; i++) {
  const k = N > 1 ? ease(i / (N - 1)) : 0, t = (frames - 1) * (f0 + (f1 - f0) * k), s = Math.sin(k * Math.PI * 2);
  await page.evaluate(`window.setView(${t}, ${side + s * sway}, ${up}, ${back}, ${yaw - s * turn})`);
  await settle(i === 0 ? 40 : 3);
  await page.screenshot({ path: join(outdir, `f${String(i).padStart(5, '0')}.jpg`), type: 'jpeg', quality: 90 });
  meta.t.push(Math.round(t * 100) / 100);
  if (i % 60 === 0) console.log(`${name}: ${i} of ${N}`);
}
await writeFile(join(outdir, 'meta.json'), JSON.stringify(meta));
console.log(`done ${name}: ${N} pictures in ${outdir}`);
await browser.close(); server.close();
