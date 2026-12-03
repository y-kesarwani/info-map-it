// Draw every frame of one video in a hidden Chrome window and join them with the voice track.
//
//   node tools/render/render.mjs PROJECT VIDEO                    full video -> PROJECT/out/VIDEO.mp4
//   node tools/render/render.mjs PROJECT VIDEO --stills 2,8,15    only still pictures at these seconds -> PROJECT/build/VIDEO/stills/
//   node tools/render/render.mjs PROJECT VIDEO --from 10 --to 20  only this part (no sound), for a quick check
//   node tools/render/render.mjs PROJECT VIDEO --out name.mp4     choose the output file name
//   node tools/render/render.mjs PROJECT VIDEO --buildings3d      3D buildings for the whole video (put flags after
//                                                                 PROJECT VIDEO). A story can also ask for them itself:
//                                                                 "buildings3d": true at the top, or in one step.
//   3D buildings come from OpenFreeMap (free, no key; credit line added). If they fail to load, the video is
//   made without them and a warning is printed.
//
// Run tools/make_story.py and tools/make_audio.py first. Needs Google Chrome and `npm install` in tools/render.
// Satellite pictures come from Esri World Imagery over the internet (only map tiles are fetched; nothing is sent
// except the tile numbers). The credit line is drawn on every frame.

import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { readFile, mkdir } from 'node:fs/promises';
import { existsSync, readFileSync } from 'node:fs';
import { extname, join, normalize, resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';

const HERE = dirname(fileURLToPath(import.meta.url));
const REPO = resolve(HERE, '..', '..');
const CHROME = process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const args = process.argv.slice(2);
const FLAGS = ['--buildings3d'];          // flags that take no value
const pos = args.filter((a, i) => !a.startsWith('--') && !(i > 0 && args[i - 1].startsWith('--') && !FLAGS.includes(args[i - 1])));
if (pos.length < 2) { console.error('use: node tools/render/render.mjs PROJECT VIDEO [--stills 2,8] [--from S --to S] [--out NAME.mp4] [--buildings3d]'); process.exit(2); }
const opt = (name, fallback) => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : fallback; };
let ROOT = resolve(pos[0]);
if (!existsSync(join(ROOT, 'project.json'))) ROOT = join(REPO, 'projects', pos[0]);
if (!existsSync(join(ROOT, 'project.json'))) { console.error('no project at', pos[0]); process.exit(2); }
const VIDEO = pos[1];
const BUILD = join(ROOT, 'build', VIDEO);
const OUT_DIR = join(ROOT, 'out');

const timeline = JSON.parse(readFileSync(join(BUILD, 'timeline.json'), 'utf8'));
const fps = Number(opt('fps', timeline.fps));
const from = Number(opt('from', 0));
const to = Math.min(Number(opt('to', timeline.total)), timeline.total);
const stills = opt('stills', null);
const outName = opt('out', VIDEO + '.mp4');

// A small local server: /_r/... is this renderer folder (page and libraries), everything else is the project folder.
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png' };
const server = createServer(async (req, res) => {
  try {
    const path = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname));
    const base = path.startsWith('/_r/') ? HERE : ROOT;
    const file = join(base, path.startsWith('/_r/') ? path.slice(3) : path);
    if (!file.startsWith(base)) throw new Error('outside root');
    const body = await readFile(file);
    res.writeHead(200, { 'content-type': TYPES[extname(file).toLowerCase()] || 'application/octet-stream', 'cache-control': 'no-store' });
    res.end(body);
  } catch { res.writeHead(404); res.end('not found'); }
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const port = server.address().port;

const browser = await puppeteer.launch({
  executablePath: CHROME, headless: true, userDataDir: join(BUILD, opt('profile', 'chrome-profile')),   // --profile NAME: parts can render side by side
  defaultViewport: { width: timeline.width, height: timeline.height, deviceScaleFactor: 1 },
  args: ['--hide-scrollbars', '--force-device-scale-factor=1', '--ignore-gpu-blocklist', '--enable-webgl', '--use-angle=metal', '--no-first-run'],
});
const page = await browser.newPage();
page.on('pageerror', (e) => console.error('page error:', e.message));
page.on('console', (m) => { if (m.type() === 'warn' && m.text().startsWith('WARNING')) console.warn(m.text()); });
const b3d = args.includes('--buildings3d') ? '&b3d=1' : '';
await page.goto(`http://127.0.0.1:${port}/_r/page.html?b=${encodeURIComponent('build/' + VIDEO)}${b3d}`, { waitUntil: 'load' });
await page.waitForFunction('window.ready === true || window.failed', { timeout: 120000 });
const failed = await page.evaluate('window.failed');
if (failed) { console.error('page failed:', failed); await browser.close(); server.close(); process.exit(1); }

const shot = () => page.screenshot({ type: 'jpeg', quality: 93, optimizeForSpeed: true });

if (stills) {
  await mkdir(join(BUILD, 'stills'), { recursive: true });
  for (const s of stills.split(',').map(Number)) {
    await page.evaluate((t) => window.renderFrame(t), s);
    const file = join(BUILD, 'stills', `t${String(s.toFixed(1)).padStart(6, '0')}.jpg`);
    await page.screenshot({ path: file, type: 'jpeg', quality: 90 });
    console.log('still', s, '->', file);
  }
} else {
  await mkdir(OUT_DIR, { recursive: true });
  const whole = from === 0 && to === timeline.total;
  const out = whole ? join(OUT_DIR, outName) : join(BUILD, `part_${from}_${to}.mp4`);
  const ff = ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', 'pipe:0'];
  if (whole) ff.push('-i', join(BUILD, 'narration.wav'));
  ff.push('-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', String(fps));
  if (whole) ff.push('-c:a', 'aac', '-b:a', '160k', '-shortest');
  ff.push('-movflags', '+faststart', out);
  const enc = spawn('ffmpeg', ff, { stdio: ['pipe', 'inherit', 'inherit'] });
  const encDone = new Promise((ok, bad) => enc.on('close', (code) => (code === 0 ? ok() : bad(new Error('ffmpeg exit ' + code)))));
  const write = (buf) => new Promise((ok) => (enc.stdin.write(buf) ? ok() : enc.stdin.once('drain', ok)));

  const first = Math.round(from * fps), last = Math.round(to * fps);
  let lastSig = null, lastBuf = null, drawn = 0;
  const began = Date.now();
  for (let f = first; f < last; f++) {
    const sig = await page.evaluate((t) => window.renderFrame(t), f / fps);
    if (sig !== lastSig || !lastBuf) { lastBuf = await shot(); lastSig = sig; drawn++; }   // same picture as before: reuse it
    await write(lastBuf);
    if ((f - first) % (fps * 10) === 0) {
      const done = (f - first) / (last - first), secs = (Date.now() - began) / 1000;
      console.log(`${(done * 100).toFixed(0)}%  video time ${(f / fps).toFixed(0)}s  elapsed ${secs.toFixed(0)}s  drawn ${drawn} of ${f - first + 1} frames`);
    }
  }
  enc.stdin.end();
  await encDone;
  console.log(`done: ${out}  (${last - first} frames, ${drawn} drawn, ${((Date.now() - began) / 1000).toFixed(0)}s)`);
}
// a Chrome with its own profile sometimes never finishes closing: give it 5 seconds, then end anyway
await Promise.race([browser.close(), new Promise((ok) => setTimeout(ok, 5000))]);
server.close();
process.exit(0);
