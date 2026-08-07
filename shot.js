const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const BASE = 'http://localhost:3000';
const OUT = 'S:\\cs\\6th sem\\Minor_Project\\linkedin_screenshots';
if (!fs.existsSync(OUT)) fs.mkdirSync(OUT, { recursive: true });

const RESUME = 'S:\\cs\\6th sem\\Minor_Project\\Resume_Samples\\AnkitResume.pdf';

async function shot(page, name) {
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(OUT, name), fullPage: true });
  console.log('captured', name);
}

async function gotoRetry(page, url, opts = {}) {
  for (let attempt = 0; attempt < 3; attempt++) {
    let errored = false;
    const onErr = () => { errored = true; };
    page.once('pageerror', onErr);
    await page.goto(url, { waitUntil: 'networkidle', ...opts });
    await page.waitForTimeout(400);
    page.off('pageerror', onErr);
    if (!errored) return;
    console.log('retrying navigation to', url, 'after transient error, attempt', attempt + 1);
    await page.waitForTimeout(800);
  }
}

async function loginAs(page, email, password) {
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(800);
  const emailTab = page.getByRole('button', { name: 'Email', exact: true });
  await emailTab.waitFor({ state: 'visible' });
  await emailTab.click();
  const emailInput = page.locator('input[type=email]');
  await emailInput.waitFor({ state: 'visible', timeout: 10000 });
  await emailInput.fill(email);
  await page.locator('input[type=password]').fill(password);
  await page.getByRole('button', { name: /Sign In/i }).click();
  await page.waitForURL(url => !url.pathname.includes('/login'), { timeout: 15000 });
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(1000);
}

const ROUTES_TO_WARM = [
  '/', '/register', '/login', '/dashboard', '/upload', '/jobs',
  '/skill-gap', '/tracker', '/notifications', '/profile', '/recruiter',
];

(async () => {
  const browser = await chromium.launch();
  const warmPage = await browser.newPage();
  console.log('warming up routes...');
  for (const r of ROUTES_TO_WARM) {
    try {
      await warmPage.goto(`${BASE}${r}`, { waitUntil: 'load', timeout: 20000 });
      await warmPage.waitForTimeout(300);
    } catch (e) { console.log('warm-up issue for', r, e.message); }
  }
  await warmPage.close();
  console.log('warm-up done');

  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  await page.addInitScript(() => {
    try { window.localStorage.setItem('careerbuilder_onboarded', '1'); } catch (e) {}
  });
  page.on('pageerror', e => console.log('PAGE ERROR:', e.message));
  page.on('console', msg => { if (msg.type() === 'error') console.log('CONSOLE ERROR:', msg.text()); });

  try {
    // 1. Landing page (logged out)
    await gotoRetry(page, BASE);
    await shot(page, '01_landing.png');

    // 2. Register page
    await gotoRetry(page, `${BASE}/register`);
    await shot(page, '02_register.png');

    // 3. Login page
    await gotoRetry(page, `${BASE}/login`);
    await shot(page, '03_login.png');

    // ── Job seeker flow ──────────────────────────────
    await loginAs(page, 'demo.seeker@example.com', 'Demo@1234');
    console.log('logged in, url =', page.url());
    await gotoRetry(page, `${BASE}/dashboard`);
    await shot(page, '04_dashboard.png');

    await gotoRetry(page, `${BASE}/upload`);
    await shot(page, '05_upload_empty.png');

    const fileInput = page.locator('input[type=file]');
    await fileInput.setInputFiles(RESUME);
    await page.waitForTimeout(1000);
    await shot(page, '06_upload_selected.png');

    const findJobsBtn = page.getByRole('button', { name: /Find Jobs Now/i });
    await findJobsBtn.click();
    // wait for extracted-skills state to render
    await page.waitForTimeout(1500);
    await shot(page, '07_upload_extracting.png');

    // wait for auto-redirect to /jobs after success animation
    await page.waitForURL('**/jobs', { timeout: 20000 });
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);
    await shot(page, '08_jobs.png');

    await gotoRetry(page, `${BASE}/skill-gap`);
    await page.waitForTimeout(1500);
    await shot(page, '09_skill_gap.png');

    await gotoRetry(page, `${BASE}/tracker`);
    await page.waitForTimeout(1500);
    await shot(page, '10_tracker.png');

    await gotoRetry(page, `${BASE}/notifications`);
    await page.waitForTimeout(1000);
    await shot(page, '11_notifications.png');

    await gotoRetry(page, `${BASE}/profile`);
    await page.waitForTimeout(1000);
    await shot(page, '12_profile.png');

    // ── Recruiter flow ──────────────────────────────
    await page.evaluate(() => { localStorage.clear(); sessionStorage.clear(); });
    await loginAs(page, 'demo.recruiter@example.com', 'Demo@1234');
    console.log('logged in as recruiter, url =', page.url());
    await gotoRetry(page, `${BASE}/recruiter`);
    await shot(page, '13_recruiter_dashboard.png');

    const searchTab = page.getByRole('button', { name: 'Search Candidates', exact: true });
    if (await searchTab.count()) await searchTab.click();
    await page.waitForTimeout(500);

    const titleField = page.locator('input[placeholder*="Job Title" i]');
    if (await titleField.count()) await titleField.fill('Full Stack Developer');
    const companyField = page.locator('input[placeholder*="Company" i]');
    if (await companyField.count()) await companyField.fill('TechCorp Solutions');

    const jdField = page.locator('textarea').first();
    if (await jdField.count()) {
      await jdField.fill('Looking for a Full Stack Developer with React, Node.js, MongoDB, TypeScript, Docker experience.');
      const searchBtn = page.getByRole('button', { name: /match candidates/i }).first();
      if (await searchBtn.count()) {
        await searchBtn.click();
        await page.waitForTimeout(3000);
      }
    }
    await shot(page, '14_recruiter_results.png');

  } catch (err) {
    console.error('SCRIPT ERROR:', err);
  } finally {
    await browser.close();
  }
})();
