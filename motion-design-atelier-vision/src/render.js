// Export image par image avec Chromium (Playwright) → ffmpeg.
// node render.js video1-services.html ../exports/out.mp4 [audio.wav]
// node render.js video1-services.html --stills 1,4,8 dossier/
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');

(async () => {
  const [html, out, extra, dir] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.addInitScript(() => { window.__EXPORT__ = true; });
  page.on('pageerror', e => console.error('PAGE ERROR', e.message));
  await page.goto('file://' + path.resolve(__dirname, html));
  await page.waitForFunction(() => window.READY === true);
  const canvas = await page.$('canvas');
  const shot = async t => { await page.evaluate(t => window.renderFrame(t), t); return canvas.screenshot({ type: 'jpeg', quality: 94 }); };

  if (out === '--stills') {
    for (const t of extra.split(',').map(Number)) await require('fs').promises.writeFile(path.join(dir, `t${t.toFixed(2)}.jpg`), await shot(t));
    await browser.close(); return;
  }
  const dur = await page.evaluate(() => window.DURATION), fps = 30, n = Math.round(dur * fps);
  const args = ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-'];
  if (extra) args.push('-i', extra);
  args.push('-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart');
  if (extra) args.push('-c:a', 'aac', '-b:a', '192k', '-shortest');
  args.push(out);
  const ff = spawn('ffmpeg', args, { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = 0; f < n; f++) {
    const buf = await shot(f / fps);
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 60 === 0) process.stdout.write(`\r${f}/${n}`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  await browser.close();
  console.log(`\nOK ${out}`);
})();
