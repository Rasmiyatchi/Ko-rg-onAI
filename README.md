# Ko'rg'on AI

Fermerlar uchun o'simlik kasalliklarini rasm orqali aniqlash, agronom tasdiqlagan tavsiyalar, ensiklopediya,
hududiy xavf xaritasi va agrodorixona (MVP-2). Pilot hudud — Toshkent viloyati. Texnik topshiriq: TZ v1.1.

## Tez ishga tushirish

Talablar: Docker Desktop, Git.

```bash
git clone https://github.com/Rasmiyatchi/Ko-rg-onAI.git
cd Ko-rg-onAI
cp .env.example .env          # Windows: copy .env.example .env
```

`.env` da to'ldiring:

1. **Gemini:** `GEMINI_API_KEY=` — asosiy kalit, imkon bo'lsa billing (pullik tarif) yoqilgan loyihadan
   (https://aistudio.google.com/apikey). Zaxira kalitlar: `GEMINI_API_KEYS=kalit2,kalit3` — har biri **boshqa** Google
   Cloud loyihasidan bo'lsin (limitlar loyiha bo'yicha hisoblanadi). Kalit limitga yetsa yoki yaroqsiz bo'lsa, tizim
   avtomatik keyingisiga o'tadi; holati admin panelda ko'rinadi.
2. **Pochta (kirish kodlari) — Gmail:**
   - Google hisobida 2 bosqichli tasdiqlashni yoqing;
   - https://myaccount.google.com/apppasswords da "App password" yarating (16 belgi);
   - `SMTP_USER=sizning@gmail.com`, `SMTP_PASSWORD=<app password>` (oddiy parol ishlamaydi).
3. `JWT_SECRET=` — tasodifiy 32+ belgi.

```bash
docker compose up -d --build
docker compose exec backend python -m app.mail_test sizning@gmail.com      # test xat — "OK" chiqishi kerak
docker compose exec backend python -m app.seed create-superadmin sizning@gmail.com   # o'zingizni super admin qilish
```

- Sayt: http://localhost:3000 — emailingizni kiriting, xatdagi kod bilan kiring.
- API hujjatlari: http://localhost:8000/api/docs (port `.env` dagi `BACKEND_PORT`)
- Birinchi ishga tushishda migratsiyalar va boshlang'ich ma'lumotlar avtomatik yuklanadi.
- Boshqaruv paneli: menyu → **Super admin panel** (`/admin`).
- Gmail kuniga taxminan 500 tagacha xat yuboradi — pilot uchun yetadi; keyinroq o'z domeningiz (SPF/DKIM) kerak bo'ladi.

### Haqiqiy pochtasiz lokal sinov (ixtiyoriy)

`.env`: `SMTP_HOST=mailpit`, `SMTP_PORT=1025`, `SMTP_SECURITY=none`, `SMTP_USER`/`SMTP_PASSWORD` bo'sh,
`COMPOSE_PROFILES=dev`, `DEV_MAILBOX_URL=http://localhost:8025`, `OTP_DEV_ECHO=true`. Barcha xatlar
http://localhost:8025 dagi lokal pochta qutisiga keladi, kod kirish oynasida ham ko'rinadi. Shu rejimda quyidagi
dev hisoblar ishlaydi (ularning manzillari haqiqiy emas, shuning uchun Gmail bilan ularga xat bormaydi):

| Email | Rol |
|---|---|
| superadmin@korgon.test | super admin |
| admin@korgon.test | admin |
| agronom@korgon.test | agronom |
| dorixona@korgon.test | dorixona egasi (DEMO dorixona, `SEED_DEMO=true` da) |
| fermer@korgon.test | fermer |

Istalgan boshqa email bilan kirsangiz, yangi fermer sifatida ro'yxatdan o'tasiz (rozilik + profil).
Telefon raqam login emas — profilda ixtiyoriy kontakt sifatida saqlanadi va dorixona yetkazib berishda ishlatiladi.

> `SEED_DEMO=true` ensiklopediyani tekshiruvsiz nashr qiladi, `DEMO-` belgili soxta mahsulot/dorixonalar va xarita
> uchun sintetik statistika qo'shadi. **Faqat sinov uchun.** Haqiqiy ishga tushirishda `false` qoldiring:
> ensiklopediya `draft` holatida bo'ladi va uni agronom panelidan nashr qiladi.

### Rollar va super admin panel

| Rol | Nima qila oladi |
|---|---|
| super admin | hammasi + **Tizim** (DB, Redis navbati, AI kalitlari, pochta holati, test xat), **Sozlamalar** (kontaktlar, e'lon, ro'yxatdan o'tishni yopish, chat, komissiya, limitlar — `.env` ni o'zgartirmasdan), **Audit jurnali**, **CSV eksport**, adminlarni tayinlash |
| admin | ko'rsatkichlar (grafiklar), foydalanuvchilar (fermer/agronom/dorixona egasi), dorixonalar, mahsulotlar, buyurtmalar, nizolar, hisob-kitob |
| agronom | ko'rik navbati, ensiklopediya va davolash usullarini nashr/tasdiqlash |
| dorixona egasi | o'z dorixonasi paneli |

- Super admin: `python -m app.seed create-superadmin EMAIL`; admin: `create-admin EMAIL`. Panelda admin faqat
  oddiy rollarni boshqaradi; admin/super admin rolini faqat super admin beradi.
- Panelda qo'shilgan foydalanuvchi parolsiz: emailiga kod keladi, birinchi kirishda shartlarga rozilik beradi.
- Xodimlarning muhim amallari (rol o'zgarishi, nashr, tasdiqlash, sozlamalar, dorixona qarorlari, eksport) audit
  jurnaliga yoziladi. Maxfiy kalitlar (Gemini, SMTP, JWT) panelda ko'rinmaydi va o'zgartirilmaydi — faqat `.env`.

### Ensiklopediya (demo)

55 ekin (sabzavot, poliz, meva, rezavor, yong'oqmevali, don, dukkakli, texnik, yem-xashak, ko'katlar) va 254 yorliq
(199 kasallik/zararkunanda/virus/parazit/buzilish + 55 "sog'lom"). Matnlar umumiy agronomik bilimlar asosida yozilgan
**qoralama** — agronom tekshiruvidan o'tishi kerak (`docs/RISKS.md`, 4-band). `SEED_DEMO=true` ularni avtomatik nashr
qiladi; prod'da agronom panelidan nashr qilinadi.

### AI dvigateli (`DIAGNOSIS_ENGINE`)

| Qiymat | Ma'nosi |
|---|---|
| `gemini` | Gemini vision (kalit va `GEMINI_MODEL` kerak). Pilot boshlanishi. |
| `local` | Faqat o'z ONNX modelimiz (`LOCAL_MODEL_PATH`). |
| `hybrid` | TZ 4.5 marshrutlash: lokal model ishonchli bo'lsa — u, aks holda Gemini ham; kelishmasa — agronom ko'rigi. Lokal model yo'q bo'lsa — faqat Gemini. |
| `mock` | Soxta natijalar, faqat dev/test (kalitsiz sinash uchun). Prod'da taqiqlangan. |

Dvigatelni almashtirish kod o'zgartirishni talab qilmaydi: `.env` ni o'zgartirib, `docker compose up -d backend worker` ni bajaring.

Lokal sozlama (2026-12-03): `DIAGNOSIS_ENGINE=hybrid`, `LOCAL_MODEL_PATH=/models/model_v0.1.onnx` — o'z modelimiz
(38 sinf, `ml/README.md`). Ishonchi yuqori bo'lsa lokal model javob beradi; o'rta bo'lsa Gemini bilan tekshiradi,
Gemini kaliti bo'lmasa lokal natija "agronom ko'rigi" belgisi bilan qaytadi.

> Model fayllari (`ml/models/*.onnx`, `*.json`) hajmi katta bo'lgani uchun gitga kiritilmaydi. Repo'ni yangi
> klonlagan bo'lsangiz, `model_v0.1.onnx` va `model_v0.1.json` ni `ml/models/` ga qo'lda joylang yoki
> `ml/README.md` bo'yicha qayta o'rgating. Model bo'lmasa `DIAGNOSIS_ENGINE=gemini` dan foydalaning.

## Tuzilma

```
backend/        FastAPI, SQLAlchemy 2, Alembic, RQ worker, Telegram bot
  app/engines/  DiagnosisEngine: gemini.py, local.py, hybrid.py, mock.py; keypool.py (Gemini kalitlari almashinuvi)
  app/routers/  auth, diagnoses, encyclopedia, agronomist, admin, superadmin, map, chat, pharmacy,
                admin_pharmacy, meta
  app/services/ diagnosis (navbat, kesh, natija), catalog (TZ 10 qoidalari), pharmacy (buyurtma holatlari),
                otp (kirish kodlari), audit (audit jurnali), runtime_settings (paneldagi sozlamalar)
  app/seed/     boshlang'ich taxonomy (draft), 55 ekinli ensiklopediya va demo ma'lumotlar
  tests/        pytest (127 test)
frontend/       React 19 + Vite + TypeScript + Tailwind; i18n: uz-Latn, uz-Cyrl, ru (src/i18n)
  e2e/          Playwright (desktop + mobil)
ml/             datasetlar (datasets.yaml, taxonomy.csv, scripts/fetch|verify|build) va o'z modelimiz:
               train / calibrate / evaluate / export_onnx (ml/README.md); ml/docs: DATASETS.md, LICENSE_REVIEW.md
docs/           AUDIT.md, RISKS.md, MODEL_EVAL.md
docker-compose.yml   db, redis, backend, worker, maintenance, frontend, mailpit (dev profile), bot (bot profile)
CHANGELOG.md    versiyalar bo'yicha o'zgarishlar
```

## Testlar

```bash
# backend
cd backend && python -m venv .venv && .venv/Scripts/pip install -e ".[dev]"   # Linux/macOS: .venv/bin/pip
.venv/Scripts/python -m pytest && .venv/Scripts/ruff check app tests

# frontend
cd frontend && npm ci
npm run typecheck && npm test && node scripts/i18n.mjs --check && npm run build

# e2e: lokal sinov rejimida (Mailpit, OTP_DEV_ECHO=true, SEED_DEMO=true, DIAGNOSIS_ENGINE=mock yoki haqiqiy kalit)
E2E_CHANNEL=chrome npx playwright test       # yoki: npx playwright install chromium

# ml dataset pipeline (GPU shart emas)
pytest ml/tests
```

CI: `.github/workflows/ci.yml` (lint, testlar, PostgreSQL'da migratsiya tekshiruvi, build, ML dataset pipeline).

## Frontendni alohida ishlab chiqish

```bash
docker compose up -d db redis backend worker
cd frontend && VITE_API_PROXY=http://127.0.0.1:8000 npm run dev    # http://localhost:3000
```

## Tarjimalar

Matnlar kodda `t("O'zbekcha matn")` ko'rinishida yoziladi. `node scripts/i18n.mjs` ularni `src/i18n/uz-Latn.json`
ga yig'adi va `uz-Cyrl.json` ni avtomatik yaratadi (transliteratsiya). `ru.json` qo'lda tarjima qilinadi.
Tarjimasi yo'q kalitlar `--check` bilan ko'rinadi.

## Prod'dan oldin

`docs/RISKS.md` ga qarang. Asosiylari: `ENV=prod`, kuchli `JWT_SECRET`, haqiqiy SMTP (`EMAIL_PROVIDER=smtp`, SPF/DKIM sozlangan domen),
`COMPOSE_PROFILES` bo'sh (Mailpit kerak emas), `DEV_MAILBOX_URL` bo'sh,
`OTP_DEV_ECHO=false`, `SEED_DEMO=false`, HTTPS, zaxira nusxalar, Gemini pullik tarifi, huquqshunos xulosasi
(shaxsiy ma'lumotlar, agrodorixona). Birinchi super adminni yaratish:

```bash
docker compose exec backend python -m app.seed create-superadmin siz@sizning-domen.uz
```
