// Rend chaque visuel en PNG 1080x1350 : node rendre.mjs 1 2 3 ...
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { join, extname, resolve } from 'node:path';
const ROOT = resolve('..'), T = { '.html': 'text/html', '.png': 'image/png', '.css': 'text/css', '.woff2': 'font/woff2', '.jpg': 'image/jpeg' };
const srv = createServer(async (q, r) => { try { const p = join(ROOT, decodeURIComponent(q.url.split('?')[0])); r.writeHead(200, { 'content-type': T[extname(p)] || 'application/octet-stream' }); r.end(await readFile(p)); } catch { r.writeHead(404); r.end(); } });
await new Promise(r => srv.listen(0, '127.0.0.1', r));
const b = await chromium.launch(), page = await b.newPage({ viewport: { width: 1080, height: 1350 } });
for (const n of process.argv.slice(2)) {
  const [se, nn] = n.includes(':') ? n.split(':') : ['1', n]; await page.goto(`http://127.0.0.1:${srv.address().port}/visuels/visuels.html?s=${se}&v=${nn}`); await page.evaluate(() => window.pret);
  await page.screenshot({ path: (se === '2' ? 'final2/mirror-' : 'final/visuel-') + String(nn).padStart(2, '0') + '.png', clip: { x: 0, y: 0, width: 1080, height: 1350 } });
}
await b.close(); srv.close(); console.log('ok');
