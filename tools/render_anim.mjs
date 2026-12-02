#!/usr/bin/env node
/* Render an HTML file containing an animated SVG into PNG frames.

Three animation styles exist in the wild and they need different treatment:

  SMIL   <animate>/<animateTransform>  -> svg.pauseAnimations() + svg.setCurrentTime(t)
  WAAPI  CSS @keyframes                -> document.getAnimations(), pause + set currentTime
  JS     requestAnimationFrame         -> no seek API; must be captured in real time

The script probes the page, seeks to two different times and compares the two
frames. If they differ, seeking works and every frame is deterministic. If they
are identical, the animation is driven by something we cannot seek, so it falls
back to real-time capture and says so in its report instead of silently emitting
a frozen clip.
*/
import { spawn, spawnSync } from 'node:child_process';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const arg = (n, d) => { const i = argv.indexOf('--' + n); return i >= 0 && argv[i + 1] !== undefined ? argv[i + 1] : d; };
const num = (n, d) => Number(arg(n, d));

const ROOT = path.resolve(arg('root', '.'));
const PAGE = arg('page', 'index.html');
const OUT = path.resolve(arg('out', path.join(HERE, '..', 'frames')));
const CHROME = arg('chrome', 'C:/Program Files/Google/Chrome/Application/chrome.exe');
const FPS = num('fps', 12);
const SECONDS = num('seconds', 4);
const WIN = num('win', 0);   // shared capture window for every arm, resolved by the caller
const W = num('width', 1000), H = num('height', 700);
const MOTION = arg('motion', 'no-preference');

if (!fs.existsSync(CHROME)) { console.error('CHROME missing: ' + CHROME); process.exit(2); }
if (!fs.existsSync(path.join(ROOT, PAGE))) { console.error('missing page: ' + path.join(ROOT, PAGE)); process.exit(2); }
fs.mkdirSync(OUT, { recursive: true });
for (const f of fs.readdirSync(OUT)) if (/^frame-\d{4}\.png$/.test(f)) fs.unlinkSync(path.join(OUT, f));

const PROFILE = path.join(OUT, `.chrome-${process.pid}-${Date.now()}`);
fs.mkdirSync(PROFILE, { recursive: true });
const sleep = ms => new Promise(r => setTimeout(r, ms));
const MIME = { '.html': 'text/html; charset=utf-8', '.svg': 'image/svg+xml', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.json': 'application/json' };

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
  if (rel === '/' || rel === '') rel = '/' + PAGE;
  const p = path.resolve(ROOT, '.' + rel);
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || !fs.statSync(p).isFile()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': MIME[path.extname(p)] || 'application/octet-stream', 'cache-control': 'no-store' });
  fs.createReadStream(p).pipe(r);
});
await new Promise(res => server.listen(0, '127.0.0.1', res));
const PORT = server.address().port;

const chrome = spawn(CHROME, [
  '--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + PROFILE,
  '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--no-default-browser-check',
  '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
  '--force-color-profile=srgb', `--window-size=${W},${H}`,
], { stdio: ['ignore', 'ignore', 'pipe'] });
let chromeErr = '';
chrome.stderr.on('data', d => { chromeErr += d; if (chromeErr.length > 20000) chromeErr = chromeErr.slice(-10000); });

let ws = null;
const finish = async (code) => {
  if (ws) try { ws.close(); } catch { }
  try { spawnSync('taskkill', ['/PID', String(chrome.pid), '/T', '/F'], { stdio: 'ignore' }); } catch { }
  await sleep(250);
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
  if (!port) throw new Error('no DevTools port; ' + chromeErr.slice(-500));

  const ver = await (await fetch('http://127.0.0.1:' + port + '/json/version')).json();
  ws = new WebSocket(ver.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

  let id = 0; const pend = new Map(); const consoleErrors = []; const exceptions = [];
  ws.onmessage = e => {
    const m = JSON.parse(e.data);
    if (m.method === 'Runtime.exceptionThrown') exceptions.push(m.params?.exceptionDetails?.text || 'exception');
    if (m.method === 'Runtime.consoleAPICalled' && m.params?.type === 'error')
      consoleErrors.push((m.params.args || []).map(a => a.value ?? a.description ?? '').join(' '));
    if (m.id && pend.has(m.id)) { const p = pend.get(m.id); pend.delete(m.id); m.error ? p.rej(new Error(JSON.stringify(m.error))) : p.res(m.result); }
  };
  const send = (method, params = {}, sessionId) => new Promise((res, rej) => {
    const k = ++id; pend.set(k, { res, rej }); ws.send(JSON.stringify({ id: k, method, params, sessionId }));
  });

  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  await send('Runtime.enable', {}, sessionId);
  await send('Page.enable', {}, sessionId);
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false }, sessionId);
  // Headless Chrome reports prefers-reduced-motion: reduce by default, and well
    // behaved pages then switch their animations off. Rendering the animation is
    // the whole point here, so ask for no-preference explicitly. Pass --motion
    // reduce to render what a reduced-motion visitor actually sees instead; that
    // view is often the only one in which the drawing is static and correct.
    await send('Emulation.setEmulatedMedia', {
      media: '',
      features: [{ name: 'prefers-reduced-motion', value: MOTION }],
    }, sessionId);
  await send('Page.navigate', { url: `http://127.0.0.1:${PORT}/${PAGE}` }, sessionId);
  await sleep(1200);

  const evaluate = async (expression) => {
    const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }, sessionId);
    if (r.exceptionDetails) throw new Error('eval failed: ' + (r.exceptionDetails.text || ''));
    return r.result?.value;
  };

  // Install one seek hook that covers both declarative animation systems.
  await evaluate(`
    (() => {
      const svg = document.querySelector('svg');
      const durs = [];
      document.querySelectorAll('animate,animateTransform,animateMotion,animateColor,set').forEach(el => {
        const d = (el.getAttribute('dur') || '').trim();
        if (!d) return;
        let v = parseFloat(d);
        if (!isFinite(v) || v <= 0) return;
        if (/ms$/.test(d)) v /= 1000;
        durs.push(v);
      });
      let cssDur = 0;
      if (document.getAnimations) {
        for (const a of document.getAnimations()) {
          try {
            const t = a.effect.getComputedTiming().duration;
            if (typeof t === 'number' && isFinite(t)) cssDur = Math.max(cssDur, t / 1000);
          } catch {}
        }
      }
      window.__anim = {
        svg: !!svg,
        smilCount: document.querySelectorAll('animate,animateTransform,animateMotion,animateColor,set').length,
        waapi: document.getAnimations ? document.getAnimations().length : 0,
        declared_durs: durs,
        css_dur_seconds: cssDur,
        detected_seconds: Math.max(cssDur, ...(durs.length ? durs : [0])),
      };
      window.__seek = (t) => {
        let hit = 0;
        const s = document.querySelector('svg');
        if (s && typeof s.pauseAnimations === 'function') { try { s.pauseAnimations(); s.setCurrentTime(t); hit++; } catch {} }
        if (document.getAnimations) {
          for (const a of document.getAnimations()) {
            try { a.pause(); a.currentTime = t * 1000; hit++; } catch {}
          }
        }
        return hit;
      };
      return JSON.stringify(window.__anim);
    })()
  `);
  const anim = JSON.parse(await evaluate('JSON.stringify(window.__anim)'));

  // Capture one full loop of whatever this arm actually built, so arms with
  // different loop lengths are compared on equal footing. --seconds overrides.
  // Two different questions get two different answers.
  //
  // "How long is this arm's loop?" is a property of the arm, and detected_seconds
  // reports it. "What window do I capture to compare arms?" must NOT be derived per
  // arm: clamping each arm's own cycle into 4..8 seconds gave one arm 8 s and another
  // 4 s, then motion-energy and canvas-that-moves were compared across windows of
  // different length. Those numbers are not comparable, and no reading of them is.
  //
  // --win sets one window for every arm. Without it the old per-arm behaviour is
  // kept, but the report says per_arm_window so a caller cannot mistake it for a
  // matched comparison.
  const detected = Number(anim.detected_seconds) || 0;
  const resolvedSeconds = WIN > 0 ? WIN
    : (SECONDS > 0 ? SECONDS
      : (detected > 0.2 ? Math.min(Math.max(detected, 4), 8) : 4));
  const secondsSource = WIN > 0 ? 'win'
    : (SECONDS > 0 ? 'flag' : (detected > 0.2 ? 'detected' : 'fallback'));
  const windowMatched = WIN > 0;

  // Clip to the drawing so frames are not mostly empty canvas.
  const boxRaw = await evaluate(`
    (() => {
      const s = document.querySelector('svg');
      if (!s) return JSON.stringify({ x: 0, y: 0, w: innerWidth, h: innerHeight });
      const r = s.getBoundingClientRect();
      if (r.width < 8 || r.height < 8) return JSON.stringify({ x: 0, y: 0, w: innerWidth, h: innerHeight });
      return JSON.stringify({ x: r.x, y: r.y, w: r.width, h: r.height });
    })()
  `);
  const box = JSON.parse(boxRaw);
  const clip = { x: Math.max(0, box.x), y: Math.max(0, box.y), width: Math.min(box.w, W), height: Math.min(box.h, H), scale: 1 };

  const shot = async () => (await send('Page.captureScreenshot', { format: 'png', clip }, sessionId)).data;

  // Does seeking actually change the picture? Probe at non-integer times: a
  // single 0-vs-1 test aliases against any animation whose period divides 1s and
  // would wrongly report that seeking is broken.
  const probes = [0, 0.31, 0.74];
  const shots = [];
  for (const t of probes) {
    await evaluate(`window.__seek(${t})`);
    await sleep(120);
    shots.push(await shot());
  }
  const seekWorks = new Set(shots).size > 1;
  const mode = seekWorks ? 'deterministic' : 'realtime';

  const total = Math.round(FPS * resolvedSeconds);
  if (seekWorks) {
    for (let i = 0; i <= total; i++) {
      const t = i / FPS;
      await evaluate(`window.__seek(${t.toFixed(4)})`);
      await sleep(45);
      const data = await shot();
      const name = 'frame-' + String(i).padStart(4, '0') + '.png';
      await fetch(`http://127.0.0.1:${PORT}/${name}`, { method: 'POST', body: Buffer.from(data, 'base64') });
      if ((i + 1) % 40 === 0) console.log('frame', i + 1, '/', total + 1);
    }
  } else {
    // No seek API: let the page run and sample on wall clock.
    const period = 1000 / FPS;
    for (let i = 0; i <= total; i++) {
      const data = await shot();
      const name = 'frame-' + String(i).padStart(4, '0') + '.png';
      await fetch(`http://127.0.0.1:${PORT}/${name}`, { method: 'POST', body: Buffer.from(data, 'base64') });
      if ((i + 1) % 40 === 0) console.log('frame', i + 1, '/', total + 1);
      const spent = Date.now() - (globalThis.__t0 || (globalThis.__t0 = Date.now()));
      const target = (i + 1) * period;
      if (target > spent) await sleep(Math.min(period, target - spent));
    }
  }

  const report = {
    page: PAGE, root: ROOT, frames: total + 1, fps: FPS,
    seconds: resolvedSeconds, seconds_source: secondsSource,
    window_matched: windowMatched,
    detected_seconds: anim.detected_seconds,
    capture_mode: mode, seek_changed_picture: seekWorks,
    animation: anim, clip,
    console_errors: consoleErrors, exceptions,
  };
  fs.writeFileSync(path.join(OUT, 'render-report.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report, null, 2));
  await finish(0);
} catch (err) {
  console.error('FAILED: ' + err.message);
  await finish(2);
}