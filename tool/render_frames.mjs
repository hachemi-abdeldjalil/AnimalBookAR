// Renders an animated HTML page to numbered JPEG frames, frame-exact: for every frame it pauses
// all CSS animations at that time (and seeks any <video>), then takes a screenshot.
//   node tool/render_frames.mjs page.html seconds outdir [fps=30] [width=1920] [height=1080]
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { CHROME, cdp } from './ar_test_lib.mjs';

const [file, seconds, outdir, fps = '30', W = '1920', H = '1080'] = process.argv.slice(2);
mkdirSync(outdir, { recursive: true });
const work = mkdtempSync(join(tmpdir(), 'frames-'));
const chrome = spawn(CHROME, ['--headless=new', '--hide-scrollbars', '--allow-file-access-from-files',
  '--autoplay-policy=no-user-gesture-required', '--remote-debugging-port=0', `--user-data-dir=${join(work, 'p')}`,
  `--window-size=${W},${H}`, 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const wsBrowser = await new Promise((ok) => {
  let buf = '';
  chrome.stderr.on('data', (d) => { buf += d; const m = buf.match(/DevTools listening on (ws:\S+)/); if (m) ok(m[1]); });
});
const targets = await (await fetch(`http://127.0.0.1:${new URL(wsBrowser).port}/json/list`)).json();
const page = await cdp(targets.find((t) => t.type === 'page').webSocketDebuggerUrl);
await page.send('Page.enable');
await page.send('Emulation.setDeviceMetricsOverride', { width: +W, height: +H, deviceScaleFactor: 1, mobile: false });
await page.send('Page.navigate', { url: pathToFileURL(file).href });
const ev = async (expression) => (await page.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result.value;
await ev(`new Promise(r => { const go = () => document.fonts.ready.then(() => setTimeout(r, 300)); document.readyState === 'complete' ? go() : addEventListener('load', go); })`);
await ev(`Promise.all([...document.querySelectorAll('video')].map(v => v.readyState >= 2 ? 0 : new Promise(r => v.addEventListener('loadeddata', r, { once: true }))))`);

const n = Math.round(+seconds * +fps);
for (let k = 0; k < n; k++) {
  const t = k / +fps;
  await ev(`(async () => {
    document.getAnimations().forEach(a => { a.pause(); a.currentTime = ${t * 1000}; });
    await Promise.all([...document.querySelectorAll('video')].map(v => new Promise(r => {
      v.pause(); const want = ${t} % v.duration;
      if (Math.abs(v.currentTime - want) < 0.001) return r();
      v.addEventListener('seeked', r, { once: true }); v.currentTime = want; })));
    await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));  // let the new time paint
  })()`);
  const { data } = await page.send('Page.captureScreenshot', { format: 'jpeg', quality: 92 });
  writeFileSync(join(outdir, String(k).padStart(5, '0') + '.jpg'), Buffer.from(data, 'base64'));
}
page.close();
chrome.kill();
console.log(`rendered ${n} frames to ${outdir}`);
