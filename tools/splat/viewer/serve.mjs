// Small local server for looking at the 3D copies in Chrome. Nothing leaves this laptop (it listens on 127.0.0.1 only).
//   node tools/splat/viewer/serve.mjs        then open http://127.0.0.1:8765/
import { createServer } from 'node:http';
import { readFile, readdir, stat } from 'node:fs/promises';
import { dirname, extname, join, normalize, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(process.env.SPLAT_DIR || (console.error('Set SPLAT_DIR to the project 3d folder'), process.exit(2)));
const pick = (p) => (p.startsWith('/viewer/') ? [HERE, join(HERE, p.slice(8))] : [ROOT, join(ROOT, p)]);
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json',
  '.jpg': 'image/jpeg', '.mp4': 'video/mp4', '.ply': 'application/octet-stream', '.wasm': 'application/wasm' };
const NAMES = {};   // optional nicer names: { tryname: 'Place, street level, month year' }

async function scenes() {
  const out = [];
  for (const name of await readdir(join(ROOT, 'out'))) {
    const dir = join(ROOT, 'out', name);
    if (!(await stat(dir)).isDirectory()) continue;
    const files = await readdir(dir), ply = files.filter((f) => f.endsWith('.ply')).sort().pop();
    if (!ply) continue;
    let poses = null;
    for (const p of [`frames/${name}/undist/poses.json`, `frames/${name}/poses.json`]) {
      try { await stat(join(ROOT, p)); poses = p; break; } catch {}
    }
    if (poses) out.push({ name, ply: `out/${name}/${ply}`, poses, fly: files.find((f) => f.startsWith('fly') && f.endsWith('.mp4')), cmp: files.includes('compare.jpg') });
  }
  return out;
}

createServer(async (req, res) => {
  try {
    const url = new URL(req.url, 'http://x');
    if (url.pathname === '/') {
      const rows = (await scenes()).map((s) => `<li><b>${NAMES[s.name] || s.name}</b><br>
        <a href="/viewer/index.html?ply=/${s.ply}&poses=/${s.poses}">Open in 3D (drag to look, scroll to move, keys 1 and 2 to step along the path)</a>
        ${s.fly ? ` &nbsp;|&nbsp; <a href="/out/${s.name}/${s.fly}">fly-through video</a>` : ''}${s.cmp ? ` &nbsp;|&nbsp; <a href="/out/${s.name}/compare.jpg">real frames beside the 3D copy</a>` : ''}</li>`).join('');
      res.writeHead(200, { 'content-type': TYPES['.html'] });
      res.end(`<!doctype html><meta charset="utf-8"><title>3D copies</title><body style="font:17px/1.6 -apple-system,Helvetica,Arial;margin:40px;max-width:900px">
        <h2>3D copies of places (built on this laptop)</h2><p>Each one is built from the team's own or free-licence video. It looks right from near the camera's own path and breaks further away. For internal use.</p><ul>${rows}</ul>`);
      return;
    }
    const [base, file] = pick(normalize(decodeURIComponent(url.pathname)));
    if (!file.startsWith(base)) throw new Error('outside');
    const body = await readFile(file);
    res.writeHead(200, { 'content-type': TYPES[extname(file).toLowerCase()] || 'application/octet-stream', 'cache-control': 'no-store' });
    res.end(body);
  } catch { res.writeHead(404); res.end('not found'); }
}).listen(8765, '127.0.0.1', () => console.log('Open http://127.0.0.1:8765/ in Chrome. Stop with Ctrl-C.'));
