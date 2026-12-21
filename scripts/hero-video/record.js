// Usage: node record.js <en|bn> <outDir>
const { chromium, EXE, login } = require('./common.js');
const fs = require('fs');
const L = {
  en: { start: 'Start writing', finish: /Finish & review/, confirm: 'Confirm and find a doctor',
        msgs: ['I have had fever and headache for 3 days', 'It is getting worse, around 102F', 'No other illness, no medicines'] },
  bn: { start: 'লিখে শুরু করুন', finish: /সারাংশ যাচাই করুন/, confirm: 'নিশ্চিত করুন ও ডাক্তার খুঁজুন',
        msgs: ['৩ দিন ধরে জ্বর আর মাথাব্যথা', 'জ্বর বাড়ছে, ১০২ ডিগ্রির মতো', 'অন্য কোনো অসুখ নেই, কোনো ওষুধ খাই না'] },
};
const HIDE = `nextjs-portal{display:none!important} *{scrollbar-width:none!important} ::-webkit-scrollbar{display:none}`;
(async () => {
  const [loc, out] = process.argv.slice(2); const T = L[loc];
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ executablePath: EXE });
  const W = 390, H = 700;
  const opts = { viewport: { width: W, height: H }, deviceScaleFactor: 1, locale: loc === 'bn' ? 'bn-BD' : 'en-US' };
  // Sign in outside the recording so the video starts on the triage screen.
  const pre = await b.newContext(opts); const pp = await pre.newPage();
  await login(pp, loc); const state = await pre.storageState(); await pre.close();
  // Warm the route so the recording does not open on a dev-compile spinner.
  const warm = await b.newContext({ ...opts, storageState: state }); const wp = await warm.newPage();
  await wp.goto(`http://localhost:3000/${loc}/triage?mode=text`, { waitUntil: 'networkidle' }); await warm.close();

  const ctx = await b.newContext({ ...opts, storageState: state });
  await ctx.addInitScript(css => { addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); s.textContent = css; document.head.append(s); }); }, HIDE);
  const p = await ctx.newPage();
  // Chrome screencast; frames of another size (e.g. before the viewport applies) are dropped.
  const frames = []; const cdp = await ctx.newCDPSession(p);
  fs.mkdirSync(`${out}/frames`, { recursive: true });
  cdp.on('Page.screencastFrame', async ({ data, metadata, sessionId }) => {
    await cdp.send('Page.screencastFrameAck', { sessionId }).catch(() => {});
    if (Math.round(metadata.deviceWidth) !== W || Math.round(metadata.deviceHeight) !== H) return;
    const f = `${out}/frames/${String(frames.length).padStart(5, '0')}.jpg`;
    fs.writeFileSync(f, Buffer.from(data, 'base64')); frames.push({ f, t: metadata.timestamp });
  });
  const t0 = Date.now(); const marks = {};
  const pause = ms => p.waitForTimeout(ms);
  await p.goto(`http://localhost:3000/${loc}/triage?mode=text`, { waitUntil: 'networkidle' });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 92 });
  marks.start = 0;
  await pause(900);
  await p.locator('main input[type=checkbox]').check(); await pause(500);
  await p.getByRole('button', { name: T.start }).click();
  const inp = p.locator('main input[type=text]');
  for (const m of T.msgs) {
    await inp.waitFor(); await inp.click();
    await inp.pressSequentially(m, { delay: 38 }); await pause(300);
    const reply = p.waitForResponse(r => r.request().method() === 'POST' && r.url().includes('/api/'), { timeout: 30000 });
    await p.locator('main button[type=submit]').click();
    await reply; await pause(1600);
  }
  await p.getByRole('button', { name: T.finish }).click();
  await p.waitForURL(/triage\/summary/, { timeout: 30000 });
  await p.locator('main').getByRole('button', { name: T.confirm }).waitFor({ timeout: 60000 });
  await pause(1500);
  for (let i = 0; i < 6; i++) { await p.mouse.wheel(0, 260); await pause(380); }
  await pause(600);
  await p.getByRole('button', { name: T.confirm }).click();
  await p.waitForTimeout(4000);
  // Centre the ranked doctors and hold on them.
  await p.evaluate(() => {
    const el = [...document.querySelectorAll('main *')].filter(e => /^(Dr\.|ডা\.)/.test(e.textContent.trim()) && e.children.length === 0);
    el[1]?.scrollIntoView({ block: 'center', behavior: 'smooth' });
  });
  await pause(800);
  marks.handover = Date.now() - t0;
  await pause(3500);
  await p.screenshot({ path: `${out}/poster.png` });
  await cdp.send('Page.stopScreencast'); await ctx.close(); await b.close();
  // Frames arrive only when the page repaints: hold each until the next one.
  const list = frames.sort((a, b) => a.t - b.t).map((x, i) => `file '${x.f.split('/').pop()}'\nduration ${((frames[i + 1]?.t ?? x.t + 0.5) - x.t).toFixed(3)}`).join('\n');
  fs.writeFileSync(`${out}/frames/list.txt`, list + `\nfile '${frames.at(-1).f.split('/').pop()}'\n`);
  fs.writeFileSync(`${out}/marks.json`, JSON.stringify(marks));
  console.log(loc, marks);
})().catch(e => { console.error(e); process.exit(1); });
