// Render the full-page Air & Fir advertisement (tools/ad/air-and-fir-ad.html) for the
// Home for the Holidays feature:  node tools/render_ad.js
// Writes assets/features/home-for-the-holidays/ad.png (2160 x 2700); then run
// python3 tools/ad/finish_ad.py for the JPEG download and the WebP the page shows.
// The page is served over local HTTP so the box faces and cartridge load from the site.
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '..');
const TYPES = { '.html': 'text/html', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg' };
const server = http.createServer((req, res) => {
  const file = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!file.startsWith(ROOT) || !fs.existsSync(file)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream' });
  fs.createReadStream(file).pipe(res);
});
server.listen(0, '127.0.0.1', async () => {
  const url = `http://127.0.0.1:${server.address().port}/tools/ad/air-and-fir-ad.html`;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: 2 });
  await page.goto(url, { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(400);
  const out = path.join(ROOT, 'assets/features/home-for-the-holidays/ad.png');
  await page.screenshot({ path: out });
  await browser.close(); server.close();
  console.log('wrote', out);
});
