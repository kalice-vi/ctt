#!/usr/bin/env node
/* Render the illustrative 100-task timeline to a GIF and still frames.
   Reads index.html read-only through a local HTTP server, drives the page's
   own CTTDemo.renderAt(t), and captures the canvas. No model calls. */
import { spawn, spawnSync } from 'node:child_process';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const val = (n, d) => { const i = argv.indexOf('--' + n); return i >= 0 && argv[i + 1] !== undefined ? argv[i + 1] : d; };
const num = (n, d) => Number(val(n, d));

const ROOT = path.resolve(val('root', HERE));
const OUT = path.resolve(val('out', path.join(HERE, 'render-out')));
const CHROME = val('chrome', 'C:/Program Files/Google/Chrome/Application/chrome.exe');
const W = num('width', 1200), H = num('height', 760);
const FPS = num('fps', 12);
const PAGE = val('page', 'index.html');
const FROM = num('from', 0), TO = num('to', 28);
const sleep = ms => new Promise(r => setTimeout(r, ms));

if (!fs.existsSync(CHROME)) { console.error('CHROME missing:', CHROME); process.exit(2); }
const pagePath = path.join(ROOT, PAGE);
if (!fs.existsSync(pagePath)) { console.error('page missing:', pagePath); process.exit(2); }
fs.mkdirSync(OUT, { recursive: true });
const PROFILE = path.join(OUT, `.chrome-profile-${process.pid}-${Date.now()}`);
fs.mkdirSync(PROFILE, { recursive: true });

const server = http.createServer((q, r) => {
  if (q.method === 'POST') {
    const name = path.basename(new URL(q.url, 'http://x').pathname);
    if (!/^frame-\d+\.png$/.test(name)) { r.writeHead(403); return r.end('forbidden'); }
    const w = fs.createWriteStream(path.join(OUT, name));
    q.pipe(w);
    w.on('finish', () => { r.writeHead(200); r.end('ok'); });
    w.on('error', e => { r.writeHead(500); r.end(String(e)); });
    return;
  }
  let rel; try { rel = decodeURIComponent(new URL(q.url, 'http://x').pathname); } catch { r.writeHead(400); return r.end(); }
  const p = path.resolve(ROOT, '.' + rel);
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || !fs.statSync(p).isFile()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': p.endsWith('.html') ? 'text/html; charset=utf-8' : 'application/octet-stream', 'cache-control': 'no-store' });
  fs.createReadStream(p).pipe(r);
});
await new Promise(res => server.listen(0, '127.0.0.1', res));
const HTTP_PORT = server.address().port;

const flags = ['--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + PROFILE,
  '--use-angle=d3d11', '--enable-webgl', '--enable-gpu', '--ignore-gpu-blocklist',
  '--hide-scrollbars', '--no-first-run', '--no-default-browser-check',
  '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
  '--window-size=' + W + ',' + H];
const chrome = spawn(CHROME, flags, { cwd: HERE, stdio: ['ignore', 'ignore', 'pipe'] });
let chromeErr = '';
chrome.stderr.on('data', d => { chromeErr += d.toString(); if (chromeErr.length > 20000) chromeErr = chromeErr.slice(-10000); });

let ws = null, frames = 0;
const finish = async code => {
  if (ws) try { ws.close(); } catch { }
  try { spawnSync('taskkill', ['/PID', String(chrome.pid), '/T', '/F'], { stdio: 'ignore' }); } catch { }
  try { chrome.kill('SIGTERM'); } catch { }
  await sleep(400);
  try { fs.rmSync(PROFILE, { recursive: true, force: true }); } catch { }
  await new Promise(res => server.close(res));
  process.exit(code);
};

try {
  let port = 0;
  for (let i = 0; i < 200; i++) {
    const f = path.join(PROFILE, 'DevToolsActivePort');
    if (fs.existsSync(f)) { port = Number(fs.readFileSync(f, 'utf8').split(/\r?\n/)[0]); if (port) break; }
    await sleep(150);
  }
  if (!port) throw new Error('DevTools port not found; ' + chromeErr.slice(-800));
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
  await send('Page.navigate', { url: `http://127.0.0.1:${HTTP_PORT}/${PAGE}?capture` }, sessionId);

  let ready = false;
  for (let i = 0; i < 300; i++) {
    const r = await send('Runtime.evaluate', { expression: 'typeof window.CTTDemo==="object"', returnByValue: true }, sessionId);
    if (r.result?.value === true) { ready = true; break; }
    await sleep(120);
  }
  if (!ready) throw new Error('CTTDemo never appeared');

  const state = await send('Runtime.evaluate', { expression: 'JSON.stringify(window.CTTDemo.state())', returnByValue: true }, sessionId);
  console.log('STATE', state.result.value);

  const total = Math.round((TO - FROM) * FPS);
  // Inclusive: sample TO as well, so the closing state (not the frame before it)
  // is the last image a reader sees.
  for (let i = 0; i <= total; i++) {
    const t = FROM + i / FPS;
    const shot = await send('Runtime.evaluate', {
      expression: `(() => { window.CTTDemo.renderAt(${t.toFixed(4)}); const c=document.querySelector('#scene'); return c.toDataURL('image/png'); })()`,
      returnByValue: true
    }, sessionId);
    const data = String(shot.result.value || '');
    const b64 = data.slice(data.indexOf(',') + 1);
    const name = 'frame-' + String(i).padStart(4, '0') + '.png';
    await fetch('http://127.0.0.1:' + HTTP_PORT + '/' + name, { method: 'POST', body: Buffer.from(b64, 'base64') });
    frames++;
    if (frames % 24 === 0) console.log('frame', frames, '/', total);
  }
  fs.writeFileSync(path.join(OUT, 'render-meta.json'), JSON.stringify({ page: PAGE, from: FROM, to: TO, fps: FPS, frames, width: W, height: H }, null, 2));
  console.log('DONE frames=' + frames);
  await finish(0);
} catch (err) {
  console.error('FAILED', err.message);
  fs.writeFileSync(path.join(OUT, 'failure.json'), JSON.stringify({ error: String(err), chromeErr: chromeErr.slice(-2000) }, null, 2));
  await finish(2);
}
