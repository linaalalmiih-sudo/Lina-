const { chromium } = require('playwright');
(async () => {
  const [file, out, vw, vh, ...units] = process.argv.slice(2);
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const p = await b.newPage({ viewport: { width: +vw, height: +vh } });
  p.on('console', m => { if (m.type() === 'error') console.log('ERR', m.text()) });
  p.on('pageerror', e => console.log('PAGEERR', e.message));
  await p.goto(file.startsWith('http')?file:'file://'+require('path').resolve(file));
  await p.waitForTimeout(9000);
  for (const u of units) {
    await p.evaluate(u => scrollTo(0, u * 20 * innerHeight / 900), +u);
    await p.waitForTimeout(2500);
    await p.screenshot({ path: `${out}-${u}.png` });
  }
  await b.close();
})();
