const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const dir = process.argv[2]; const outDir = process.argv[3]; const list = process.argv.slice(4);
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  for (const s of list) {
    const p = await ctx.newPage();
    await p.goto('file://' + path.resolve(dir, s, 'index.html'), { waitUntil: 'load', timeout: 30000 }).catch(()=>{});
    await p.waitForTimeout(2600);
    await p.screenshot({ path: path.join(outDir, s + '-1.png') });
    await p.evaluate(() => { document.querySelectorAll('.rv,.card').forEach(e => e.classList.add('in')); window.scrollTo(0, document.getElementById('services').offsetTop - 60); });
    await p.waitForTimeout(900);
    await p.screenshot({ path: path.join(outDir, s + '-2.png') });
    await p.evaluate(() => window.scrollTo(0, document.querySelector('.gal').offsetTop - 200));
    await p.waitForTimeout(700);
    await p.screenshot({ path: path.join(outDir, s + '-3.png') });
    await p.close();
  }
  await b.close();
})();
