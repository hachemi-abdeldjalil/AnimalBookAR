// Records the real AR camera screen (app/assets/ar, the page the app shows) as a video: a simulated
// phone camera films a printed page, the tracker finds it and the 3D model comes alive; halfway a
// tap names a body part. Output: tool/test-output/ar-<page>-demo.mp4 (for tool/make_pitch_video.py).
//   node tool/record_ar_demo.mjs [page=horse] [seconds=12] [lang=ar]
import { spawn, execFileSync } from 'node:child_process';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { CHROME, ROOT, cdp, serve, sleep } from './ar_test_lib.mjs';

const [pageId = 'horse', seconds = '12', lang = 'ar'] = process.argv.slice(2);
const SKIP = 3;  // seconds of "Starting the camera…" cut from the start
const work = mkdtempSync(join(tmpdir(), 'ardemo-'));
const ff = (...a) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...a]);

// the camera: 1.5 s of desk, then the page held under the phone, moving a little like a hand
const desk = 'color=c=0x7a5a3c:s=480x640:r=15';
const d = +seconds + SKIP + 4;
ff('-f', 'lavfi', '-i', `${desk}:d=${d}`, '-loop', '1', '-t', String(d), '-r', '15', '-i', join(ROOT, 'book', 'pages', `${pageId}.png`),
  '-filter_complex',
  '[1:v]scale=-1:600,pad=iw+40:ih+40:20:20:color=0x7a5a3c,' +
  'perspective=x0=70:y0=0:x1=W-70:y1=0:x2=0:y2=H:x3=W:y3=H:sense=destination,scale=iw:ih*0.72[p];' +
  "[0:v][p]overlay=x='(W-w)/2+12*sin(t*1.1)':y='if(lt(t,1.5),H,(H-h)/2+8*cos(t*0.9)+max(0,(2.3-t))*400)'",
  '-pix_fmt', 'yuv420p', '-t', String(d), '-f', 'yuv4mpegpipe', join(work, 'cam.y4m'));

const server = await serve();
const chrome = spawn(CHROME, ['--headless=new', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
  '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', `--use-file-for-fake-video-capture=${join(work, 'cam.y4m')}`,
  '--autoplay-policy=no-user-gesture-required', '--remote-debugging-port=0', `--user-data-dir=${join(work, 'profile')}`,
  '--window-size=390,844', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const wsBrowser = await new Promise((ok) => {
  let buf = '';
  chrome.stderr.on('data', (x) => { buf += x; const m = buf.match(/DevTools listening on (ws:\S+)/); if (m) ok(m[1]); });
});
const targets = await (await fetch(`http://127.0.0.1:${new URL(wsBrowser).port}/json/list`)).json();
const page = await cdp(targets.find((t) => t.type === 'page').webSocketDebuggerUrl);
await page.send('Page.enable');
await page.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });

// record every painted frame with its time
const frames = [];
page.on((msg) => {
  if (msg.method !== 'Page.screencastFrame') return;
  frames.push({ data: msg.params.data, t: msg.params.metadata.timestamp });
  page.send('Page.screencastFrameAck', { sessionId: msg.params.sessionId }).catch(() => {});
});
await page.send('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/index.html?lang=${lang}` });
await sleep(1500);
await page.send('Page.startScreencast', { format: 'jpeg', quality: 90, maxWidth: 780, maxHeight: 1688, everyNthFrame: 1 });
const ev = async (e) => (await page.send('Runtime.evaluate', { expression: e, returnByValue: true })).result.value;
const t0 = Date.now();
let tapped = false;
while (Date.now() - t0 < (+seconds + SKIP) * 1000) {
  await sleep(250);
  if (!tapped && Date.now() - t0 > (SKIP + +seconds / 2) * 1000) {  // halfway: tap the first body part on screen
    const at = await ev('JSON.stringify((window.__arState || {}).partsAt || null)').then(JSON.parse).catch(() => null);
    const p = at && Object.values(at)[0];
    if (p) {
      for (const type of ['mousePressed', 'mouseReleased']) {
        await page.send('Input.dispatchMouseEvent', { type, x: p[0], y: p[1], button: 'left', clickCount: 1 });
      }
      tapped = true;
    }
  }
}
await page.send('Page.stopScreencast');
const state = await ev('JSON.stringify(window.__arState || null)');
chrome.kill();
server.close();

// frames have uneven timing: give each its real duration, then resample to a steady 30 fps
const list = [];
frames.forEach((f, i) => {
  const name = `f${String(i).padStart(5, '0')}.jpg`;
  writeFileSync(join(work, name), Buffer.from(f.data, 'base64'));
  const dur = i + 1 < frames.length ? frames[i + 1].t - f.t : 1 / 30;
  list.push(`file '${name}'`, `duration ${dur.toFixed(4)}`);
});
writeFileSync(join(work, 'list.txt'), list.join('\n') + '\n');
const out = join(ROOT, 'tool', 'test-output', `ar-${pageId}-demo.mp4`);
ff('-ss', String(SKIP), '-f', 'concat', '-safe', '0', '-i', join(work, 'list.txt'), '-vf', 'fps=30,scale=780:-2', '-pix_fmt', 'yuv420p',
  '-c:v', 'libx264', '-crf', '18', out);
console.log(`recorded ${frames.length} frames, tapped a part: ${tapped}, found: ${JSON.parse(state || '{}').found ?? 'n/a'}`);
console.log('wrote', out);
