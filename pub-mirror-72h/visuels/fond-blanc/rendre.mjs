import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { join, extname, resolve } from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const ROOT = resolve('../..'), T = { '.html': 'text/html', '.png': 'image/png', '.css': 'text/css', '.woff2': 'font/woff2' };
const srv = createServer(async (q, r) => { try { const p = join(ROOT, decodeURIComponent(q.url.split('?')[0])); r.writeHead(200, { 'content-type': T[extname(p)] || 'application/octet-stream' }); r.end(await readFile(p)); } catch { r.writeHead(404); r.end(); } });
await new Promise(r => srv.listen(0, '127.0.0.1', r));
const K = +(process.env.K || 1), b = await chromium.launch(), page = await b.newPage({ viewport: { width: Math.round(1080 * K), height: Math.round(1350 * K) } });
for (const n of (process.argv.slice(2).length ? process.argv.slice(2) : ['1', '2'])) { await page.goto(`http://127.0.0.1:${srv.address().port}/visuels/fond-blanc/titre.html?v=${n}&k=${K}`); await page.evaluate(() => window.pret); await page.screenshot({ path: `gloss-fond-blanc-${n}.png` }); }
await b.close(); srv.close(); console.log('ok');
