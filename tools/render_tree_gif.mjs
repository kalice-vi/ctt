#!/usr/bin/env node
/* Render the decision-tree illustration to PNG frames.

Drives window.CTTTreeDemo.seek(t) with the camera already parked by overview(),
so the whole map stays framed while the dots move — the same read as the page's
Overview button. Frames are assembled into a GIF by tools/make_gif.py.
*/
import { spawn, spawnSync } from 'node:child_process';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const argv = process.argv.slice(2);
const val = (n, d) => { const i = argv.indexOf('--' + n); return i >= 0 && argv[i + 1] !== undefined ? argv[i + 1] : d; };
const num = (n, d) => Number(val(n, d));

const OUT = path.resolve(val('out', path.join(ROOT, 'render-tree')));
const CHROME = val('chrome', 'C:/Program Files/Google/Chrome/Application/chrome.exe');
const PAGE = val('page', 'ctt-decision-tree.html');
const FPS = num('fps', 10);
const FROM = num('from', 0), TO = num('to', 44);
const clipW = num('clipw', 1200), clipH = num('cliph', 760);
const W = num('width', 1480), H = num('height', 1240);
const sleep = ms => new Promise(r => setTimeout(r, ms));

if (!fs.existsSync(CHROME)) { console.error('CHROME missing', CHROME); process.exit(2); }
fs.mkdirSync(OUT, { recursive: true });
const PROFILE = path.join(OUT, `.chrome-profile-${process.pid}-${Date.now()}`);
fs.mkdirSync(PROFILE, { recursive: true });

const server = http.createServer((q, r) => {
  if (q.method === 'POST') {
    const name = path.basename(new URL(q.url, 'http://x').pathname);
    if (!/^frame-\d{4}\.png$/.test(name)) { r.writeHead(403); return r.end('no'); }
    const w = fs.createWriteStream(path.join(OUT, name));
    q.pipe(w);
    w.on('finish', () => { r.writeHead(200); r.end('ok'); });
    return;
  }
  let rel; try { rel = decodeURIComponent(new URL(q.url, 'http://x').pathname); } catch { r.writeHead(400); return r.end(); }
  const p = path.resolve(ROOT, '.' + rel);
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || !fs.statSync(p).isFile()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': p.endsWith('.html') ? 'text/html; charset=utf-8' : 'application/octet-stream', 'cache-control': 'no-store' });
  fs.createReadStream(p).pipe(r);
});
await new Promise(res => server.listen(0, '127.0.0.1', res));
const PORT = server.address().port;

const chrome = spawn(CHROME, [
  '--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + PROFILE,
  '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--no-default-browser-check',
  '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
  `--window-size=${W},${H}`,
], { stdio: ['ignore', 'ignore', 'pipe'] });
let chromeErr = '';
chrome.stderr.on('data', d => { chromeErr += d; if (chromeErr.length > 20000) chromeErr = chromeErr.slice(-10000); });

let ws = null;
const finish = async code => {
  if (ws) try { ws.close(); } catch { }
  try { spawnSync('taskkill', ['/PID', String(chrome.pid), '/T', '/F'], { stdio: 'ignore' }); } catch { }
  await sleep(300);
  try { fs.rmSync(PROFILE, { recursive: true, force: true }); } catch { }
  await new Promise(res => server.close(res));
  process.exit(code);
};

try {
  let port = 0;
  for (let i = 0; i < 300; i++) {
    const f = path.join(PROFILE, 'DevToolsActivePort');
    if (fs.existsSync(f)) { port = Number(fs.readFileSync(f, 'utf8').split(/\r?\n/)[0]); if (port) break; }
    await sleep(150);
  }
  if (!port) throw new Error('no DevTools port; ' + chromeErr.slice(-600));
  const ver = await (await fetch('http://127.0.0.1:' + port + '/json/version')).json();
  ws = new WebSocket(ver.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0; const pend = new Map();
  ws.onmessage = e => {
    const m = JSON.parse(e.data);
    if (m.id && pend.has(m.id)) { const p = pend.get(m.id); pend.delete(m.id); m.error ? p.rej(new Error(JSON.stringify(m.error))) : p.res(m.result); }
  };
  const send = (method, params = {}, sessionId) => new Promise((res, rej) => { const k = ++id; pend.set(k, { res, rej }); ws.send(JSON.stringify({ id: k, method, params, sessionId })); });

  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  await send('Runtime.enable', {}, sessionId);
  await send('Page.enable', {}, sessionId);
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false }, sessionId);
  await send('Page.navigate', { url: `http://127.0.0.1:${PORT}/${PAGE}?capture` }, sessionId);

  let ready = false;
  for (let i = 0; i < 300; i++) {
    const r = await send('Runtime.evaluate', { expression: 'typeof window.CTTTreeDemo==="object"', returnByValue: true }, sessionId);
    if (r.result?.value === true) { ready = true; break; }
    await sleep(120);
  }
  if (!ready) throw new Error('CTTTTreeDemo never appeared');

  // Park the camera on the whole map once; `overview()` sets autoFollow=false,
  // so subsequent seeks no longer chase a single branch.
  await send('Runtime.evaluate', { expression: 'window.CTTTreeDemo.overview()', returnByValue: true }, sessionId);

  // Clip to the canvas so the frames contain only the map, not the whole page.
  const box = await send('Runtime.evaluate', {
    expression: `(()=>{const c=document.querySelector('#scene').getBoundingClientRect();
      return JSON.stringify({x:c.x,y:c.y,w:c.width,h:c.height});})()`,
    returnByValue: true,
  }, sessionId);
  const rect = JSON.parse(box.result.value);
  const scaleX = clipW / rect.w, scaleY = clipH / rect.h;
  const clip = { x: rect.x, y: rect.y, width: rect.w, height: rect.h, scale: Math.min(scaleX, scaleY) };

  const total = Math.round((TO - FROM) * FPS);
  for (let i = 0; i <= total; i++) {
    const t = FROM + i / FPS;
    await send('Runtime.evaluate', { expression: `window.CTTTreeDemo.seek(${t.toFixed(3)})`, returnByValue: true }, sessionId);
    const shot = await send('Page.captureScreenshot', { format: 'png', clip }, sessionId);
    const name = 'frame-' + String(i).padStart(4, '0') + '.png';
    await fetch(`http://127.0.0.1:${PORT}/${name}`, { method: 'POST', body: Buffer.from(shot.data, 'base64') });
    if ((i + 1) % 50 === 0) console.log('frame', i + 1, '/', total + 1);
  }
  fs.writeFileSync(path.join(OUT, 'render-meta.json'), JSON.stringify({ page: PAGE, from: FROM, to: TO, fps: FPS, frames: total + 1, clip }, null, 2));
  console.log('DONE frames=' + (total + 1));
  await finish(0);
} catch (err) {
  console.error('FAILED', err.message);
  await finish(2);
}
