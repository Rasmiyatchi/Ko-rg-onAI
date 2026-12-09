import { expect, Page, test } from '@playwright/test';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

// Dev seed users (backend/app/seed). OTP_DEV_ECHO=true shows the code in the form; with the Mailpit
// container (COMPOSE_PROFILES=dev) the code can also be read from the real e-mail.
const SUPERADMIN = 'superadmin@korgon.test';
const AGRONOMIST = 'agronom@korgon.test';
const PHARMACY_OWNER = 'dorixona@korgon.test';
const MAILPIT = process.env.E2E_MAILPIT || 'http://localhost:8025';
const shots = path.join(__dirname, '..', 'test-results', 'shots');
const freshEmail = (tag: string) => `e2e-${tag}-${Date.now()}@korgon.test`;

async function codeFromMailbox(email: string): Promise<string> {
  for (let i = 0; i < 20; i++) {
    const res = await fetch(`${MAILPIT}/api/v1/search?query=${encodeURIComponent(`to:"${email}"`)}`);
    const data = await res.json();
    const subject: string | undefined = data.messages?.[0]?.Subject;
    if (subject) return subject.match(/(\d{6})/)![1];
    await new Promise((r) => setTimeout(r, 500));
  }
  throw new Error(`no e-mail for ${email} in Mailpit`);
}

async function login(page: Page, email: string, opts: { fromMailbox?: boolean } = {}) {
  await page.goto('/login');
  await page.getByPlaceholder('ism@gmail.com').fill(email);
  await page.getByRole('button', { name: 'Kod olish' }).click();
  const hint = page.getByText(/Kod: \d{6}/);
  // one code per address per minute (TZ 9): when suites run back to back, wait the time the page asks for
  const limited = page.getByText(/(\d+) soniyadan keyin/);
  const first = await Promise.race([
    hint.waitFor().then(() => 'ok'),
    limited.waitFor().then(() => 'limited'),
  ]);
  if (first === 'limited') {
    const secs = Number((await limited.innerText()).match(/(\d+) soniyadan/)![1]);
    await page.waitForTimeout((secs + 2) * 1000);
    await page.getByRole('button', { name: 'Kod olish' }).click();
  }
  await expect(hint).toBeVisible();
  const code = opts.fromMailbox ? await codeFromMailbox(email) : (await hint.innerText()).match(/(\d{6})/)![1];
  await page.getByPlaceholder('••••••').fill(code);
  await page.getByRole('button', { name: 'Kirish', exact: true }).click();
  // new user: consent step (TZ M1), then first-time profile
  const consent = page.getByRole('heading', { name: "Ro'yxatdan o'tish" });
  const outcome = await Promise.race([
    consent.waitFor().then(() => 'consent'),
    page.waitForURL((u) => !u.pathname.startsWith('/login')).then(() => 'in'),
  ]);
  if (outcome === 'consent') {
    const boxes = page.getByRole('checkbox');
    await boxes.nth(0).check();
    await boxes.nth(1).check();
    await page.getByRole('button', { name: 'Davom etish' }).click();
    await page.waitForURL(/\/profile/);
    await page.getByLabel('Ismingiz').fill('E2E Fermer');
    await page.getByLabel('Telefon (ixtiyoriy)').fill('+998 90 765 43 21');
    await page.getByLabel('Tuman').selectOption('parkent');
    await page.getByRole('button', { name: 'Davom etish' }).click();
    await page.waitForURL(/\/analyzer/);
  }
}

test('landing renders without old contacts or fake accuracy claims', async ({ page }, info) => {
  await page.goto('/');
  await expect(page.getByText("Ko'rg'on").first()).toBeVisible();
  const html = await page.content();
  expect(html).not.toContain('AbdulazizAlimov');
  expect(html).not.toContain('98% Aniqlikda');
  await page.screenshot({ path: `${shots}/${info.project.name}-landing.png`, fullPage: false });
});

test('farmer: diagnosis flow end-to-end', async ({ page }, info) => {
  // brand-new user -> consent + profile flow; the code is taken from the real e-mail in Mailpit
  await login(page, freshEmail(info.project.name), { fromMailbox: true });
  await page.goto('/analyzer');
  // step 1: choose the crop -> the model answers only among potato labels and says what it knows
  await page.getByRole('button', { name: /^Kartoshka \d+ ta holat/ }).click();
  await expect(page.getByText(/Model Kartoshka bo'yicha taniydi/)).toBeVisible();
  await page.locator('input[type=file]').first().setInputFiles(path.join(__dirname, '..', 'public', 'demo-samples', 'potato-blight.jpg'));
  await page.getByRole('button', { name: 'Tahlil qilish' }).click();
  await page.waitForURL(/\/diagnoses\/\d+/);
  // wait for the result itself: a real model on CPU takes seconds, and "Tahlil ketmoqda" may not have appeared yet
  await expect(page.getByText(/AI ishonchi|Aniq aniqlanmadi|Aniq emas|Rasm sifati yetarli emas|o'simlik topilmadi|Hozir band|sozlanmagan|O'simlik sog'lom/).first()).toBeVisible({ timeout: 60_000 });
  await expect(page.getByText('Tahlil ketmoqda')).toBeHidden();
  await page.screenshot({ path: `${shots}/${info.project.name}-diagnosis.png`, fullPage: true });
  await page.goto('/history');
  await expect(page.getByText('Tashxislar tarixi')).toBeVisible();
});

test('encyclopedia: Cyrillic search and language switch', async ({ page }, info) => {
  await page.goto('/encyclopedia');
  await page.getByPlaceholder(/Qidiruv/).fill('буғдой');
  await expect(page.getByRole('link', { name: "Bug'doy" })).toBeVisible();
  if (info.project.name === 'desktop') {
    await page.getByRole('button', { name: 'Рус' }).click();
    await expect(page.getByText('Энциклопедия растений')).toBeVisible();
    await page.getByRole('button', { name: 'Ўзб' }).click();
    await expect(page.getByText('Ўсимликлар энциклопедияси')).toBeVisible();
    await page.screenshot({ path: `${shots}/${info.project.name}-encyclopedia-cyrl.png` });
    await page.getByRole('button', { name: "O'zb" }).click();
  }
});

test('agronomist panel opens review queue', async ({ page }, info) => {
  test.skip(info.project.name !== 'desktop', 'staff panel is checked on desktop');
  await login(page, AGRONOMIST);
  await page.goto('/agronomist');
  await expect(page.getByText("Ko'rik navbati").first()).toBeVisible();
  await page.screenshot({ path: `${shots}/${info.project.name}-agronomist.png` });
});

test('super admin: dashboard, announcement setting, system status, audit', async ({ page }, info) => {
  test.skip(info.project.name !== 'desktop', 'staff panel is checked on desktop (phone width via viewport below)');
  await login(page, SUPERADMIN);
  await page.goto('/admin');
  await expect(page.getByText('Super admin').first()).toBeVisible();
  await expect(page.getByText('Kunlik tashxislar').first()).toBeVisible();
  await expect(page.locator('svg[role=img]').first()).toBeVisible();
  await page.screenshot({ path: `${shots}/desktop-superadmin-dashboard.png`, fullPage: true });

  // runtime setting -> announcement banner for everyone, then back to the .env default
  const text = `E2E e'lon ${Date.now()}`;
  await page.getByRole('button', { name: 'Sozlamalar', exact: true }).click();
  await page.getByLabel("E'lon (o'zbekcha)").fill(text);
  await page.getByRole('button', { name: 'Saqlash' }).click();
  await expect(page.getByText(/^Saqlandi\./)).toBeVisible();
  await page.reload();
  await expect(page.getByText(text)).toBeVisible();
  await page.screenshot({ path: `${shots}/desktop-superadmin-settings.png`, fullPage: true });
  await page.getByRole('button', { name: 'Standartga qaytarish' }).first().click();
  await expect(page.getByText(/^Saqlandi\./)).toBeVisible();
  await page.reload();
  await expect(page.getByText(text)).toBeHidden();

  await page.getByRole('button', { name: 'Tizim', exact: true }).click();
  await expect(page.getByText("Ma'lumotlar bazasi")).toBeVisible();
  await expect(page.getByText('Ishlayapti').first()).toBeVisible();
  await page.screenshot({ path: `${shots}/desktop-superadmin-system.png`, fullPage: true });

  await page.getByRole('button', { name: 'Audit jurnali' }).click();
  await expect(page.getByText("Sozlamalar o'zgartirildi").first()).toBeVisible();

  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole('button', { name: "Ko'rsatkichlar" }).click();
  await expect(page.getByText('Kunlik tashxislar').first()).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(1);
  await page.screenshot({ path: `${shots}/phone-superadmin-dashboard.png`, fullPage: true });
});

test('MVP-2: recommendation -> buy -> order -> pharmacy accepts', async ({ page, browser }, info) => {
  test.skip(info.project.name !== 'desktop', 'checked on desktop');
  // requires SEED_DEMO=true (DEMO pharmacies + approved DEMO chemical treatment for tomato late blight)
  await login(page, freshEmail('buyer')); // new farmer in Parkent (profile phone is used for delivery)
  await page.goto('/disease/tomato-late-blight');
  await page.getByRole('button', { name: 'Sotib olish' }).first().click();
  await page.getByRole('button', { name: 'Tanlash' }).first().click();
  await page.getByPlaceholder("Qishloq/mahalla, ko'cha, uy").fill('Parkent, Sinov ko\'chasi 1');
  await page.screenshot({ path: `${shots}/desktop-checkout.png` });
  await page.getByRole('button', { name: 'Buyurtma berish' }).click();
  await page.waitForURL(/\/orders\/\d+/);
  const orderId = page.url().split('/').pop()!;
  await expect(page.getByText('Yangi — dorixona javobini kutmoqda').first()).toBeVisible();
  await page.screenshot({ path: `${shots}/desktop-order.png`, fullPage: true });

  const owner = await (await browser.newContext()).newPage();
  await login(owner, PHARMACY_OWNER); // DEMO pharmacy owner (Qibray, delivers to Parkent)
  await owner.goto('/pharmacy');
  await expect(owner.getByText(`#${orderId}`)).toBeVisible();
  await owner.screenshot({ path: `${shots}/desktop-pharmacy-panel.png`, fullPage: true });
  await owner.getByRole('button', { name: 'Qabul qilish' }).first().click();
  await owner.getByRole('button', { name: 'Jarayonda' }).click();
  await expect(owner.getByText(`#${orderId}`)).toBeVisible();
  await expect(owner.getByText('Qabul qilindi').first()).toBeVisible();

  await page.reload();
  await expect(page.getByText('Qabul qilindi').first()).toBeVisible();
});
