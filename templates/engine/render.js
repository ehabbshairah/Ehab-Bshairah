// Generic frame renderer: any HTML page that defines window.setData(data) and window.render(t) becomes a video.
// node render.js PAGE.html DATA.json OUT.(mp4|mov) [--alpha] [--workers 4] [--fps 30]
// node render.js PAGE.html DATA.json --preview OUTDIR t1 t2 ...      (PNG stills, for checking)
// DATA.json must contain "total" (seconds). With --alpha the output is a PNG-in-MOV with transparency.
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path'); const { spawn } = require('child_process');
const args = process.argv.slice(2); const opt = (k, d) => { const i = args.indexOf(k); return i < 0 ? d : args[i + 1]; };
const [page, dataFile] = args; const data = JSON.parse(fs.readFileSync(dataFile, 'utf8'));
const W = data.width || 1080, H = data.height || 1920, FPS = +opt('--fps', data.fps || 30), ALPHA = args.includes('--alpha');
async function open(b) {
  const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  p.on('pageerror', e => console.error('page error:', e.message));
  await p.goto('file://' + path.resolve(page)); await p.evaluate(d => window.setData(d), data);
  await p.evaluate(() => document.fonts.ready);
  await p.evaluate(() => Promise.all([...document.images].map(i => i.complete ? 1 : new Promise(r => { i.onload = r; i.onerror = r; }))));
  return p;
}
async function worker(s, e, out) {
  const b = await chromium.launch(); const p = await open(b);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'png', '-i', '-',
    ...(ALPHA ? ['-c:v', 'png', '-pix_fmt', 'rgba'] : ['-c:v', 'libx264', '-crf', '15', '-preset', 'fast', '-pix_fmt', 'yuv420p']), out]);
  for (let f = s; f < e; f++) {
    await p.evaluate(t => window.render(t), f / FPS);
    const buf = await p.screenshot({ omitBackground: ALPHA, type: 'png' });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close();
}
(async () => {
  if (args.includes('--preview')) {
    const dir = opt('--preview'); fs.mkdirSync(dir, { recursive: true });
    const ts = args.slice(args.indexOf('--preview') + 2); const b = await chromium.launch(); const p = await open(b);
    for (const t of ts) { await p.evaluate(t => window.render(t), +t); await p.screenshot({ path: `${dir}/t_${t}.png`, omitBackground: ALPHA }); }
    await b.close(); return;
  }
  const out = args[2], N = Math.round(data.total * FPS), K = +opt('--workers', 4), ext = ALPHA ? '.mov' : '.mp4';
  const parts = [...Array(K)].map((_, i) => [Math.floor(i * N / K), Math.floor((i + 1) * N / K), `${out}.part${i}${ext}`]);
  const t0 = Date.now(); await Promise.all(parts.map(([s, e, o]) => worker(s, e, o)));
  fs.writeFileSync(out + '.list', parts.map(p => `file '${path.resolve(p[2])}'`).join('\n'));
  await new Promise((r, j) => spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', out + '.list', '-c', 'copy', out], { stdio: 'inherit' }).on('close', c => c ? j(c) : r()));
  parts.forEach(p => fs.unlinkSync(p[2])); fs.unlinkSync(out + '.list');
  console.log(`${out}: ${N} frames in ${((Date.now() - t0) / 1000).toFixed(0)}s`);
})();
