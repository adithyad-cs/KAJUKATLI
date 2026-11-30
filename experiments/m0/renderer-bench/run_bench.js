// Isolated renderer benchmark driver (scratchpad only). Serves local files via request interception.
// Usage: node run_bench.js SCRATCH_DIR OUT_JSON "engine:mode:dims:frames" ...
const { chromium } = require('playwright');
const fs = require('fs'); const path = require('path');
const [, , SCR, OUT, ...cfgs] = process.argv;
const roots = { '/pkgs/': path.join(SCR, 'pkgs'), '/web/': path.join(SCR, 'bench', 'web') };
const ctype = f => f.endsWith('.js') ? 'text/javascript' : f.endsWith('.html') ? 'text/html' : f.endsWith('.json') ? 'application/json' : 'application/octet-stream';
(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-precise-memory-info'] });
  const results = [];
  for (const c of cfgs) {
    const [engine, mode, dims, frames] = c.split(':');
    const ctx = await browser.newContext({ viewport: { width: 1000, height: 600 }, deviceScaleFactor: 1 });
    await ctx.route('http://bench.local/**', async route => {
      const u = new URL(route.request().url()); const pre = Object.keys(roots).find(p => u.pathname.startsWith(p));
      if (!pre) return route.fulfill({ status: 404, body: 'nf' });
      const file = path.join(roots[pre], u.pathname.slice(pre.length));
      if (!file.startsWith(roots[pre]) || !fs.existsSync(file)) return route.fulfill({ status: 404, body: 'nf' });
      route.fulfill({ status: 200, contentType: ctype(file), body: fs.readFileSync(file) });
    });
    const page = await ctx.newPage(); const logs = [];
    page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.text().slice(0, 200)); });
    page.on('pageerror', e => logs.push('pageerror: ' + String(e.message).slice(0, 200)));
    const page_ = engine === 'three' ? 'three_bench.html' : (engine === 'switch' ? 'switch_bench.html' : 'vtk_bench.html');
    const t0 = Date.now(); let r;
    try {
      await page.goto(`http://bench.local/web/${page_}?mode=${mode}&dims=${dims}&frames=${frames}&size=960x540`, { timeout: 60000 });
      await page.waitForFunction(() => window.__BENCH_RESULT__, null, { timeout: 300000, polling: 500 });
      r = await page.evaluate(() => window.__BENCH_RESULT__);
      if (mode === 'mip' || mode === 'iso' || mode === 'composite' || mode === 'slices' || mode === 'marching' || mode === 'clip') {
        const shot = path.join(SCR, 'bench', 'out', `${engine}_${mode}_${dims}.png`); await page.screenshot({ path: shot }); r.screenshot = path.basename(shot);
      }
    } catch (e) { r = { engine, mode, dims, errors: ['driver: ' + String(e.message).split('\n')[0]] }; }
    r.wallSec = +((Date.now() - t0) / 1000).toFixed(1); r.consoleIssues = logs.slice(0, 5);
    console.log(JSON.stringify(r)); results.push(r);
    await ctx.close();
  }
  await browser.close();
  const prev = fs.existsSync(OUT) ? JSON.parse(fs.readFileSync(OUT, 'utf8')) : [];
  fs.writeFileSync(OUT, JSON.stringify(prev.concat(results), null, 1));
})();
