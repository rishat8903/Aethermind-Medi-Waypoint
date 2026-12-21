const { chromium } = require('playwright');
exports.EXE = process.env.CHROME_PATH || undefined;
exports.chromium = chromium;
const fs = require('fs');
const SEED = require('path').join(__dirname, '../../backend/apps/common/management/commands/seed_bangladesh.py');
const src = fs.readFileSync(SEED, 'utf8');
exports.PASS = src.match(/"--password", default="([^"]+)"/)[1];
exports.EMAIL = 'patient0001@' + src.match(/DOMAIN = "([^"]+)"/)[1];
exports.login = async (p, loc) => {
  await p.goto(`http://localhost:3000/${loc}/login`, { waitUntil: 'networkidle' });
  await p.locator('input[type=text]').fill(exports.EMAIL);
  await p.locator('input[type=password]').fill(exports.PASS);
  await p.locator('button[type=submit]').first().click();
  await p.waitForURL(u => !u.pathname.endsWith('/login'), { timeout: 15000 });
};
exports.dump = p => p.$$eval('main input,main textarea,main button,main a', els => els.map(e => `${e.tagName} ${e.type||''} href=${e.getAttribute('href')||''} | ${(e.innerText||e.placeholder||e.getAttribute('aria-label')||'').trim().replace(/\s+/g,' ').slice(0,60)}`).join('\n'));
