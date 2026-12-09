# Changelog

## 0.4.0 — 2026-12-02

### Qo'shildi
- **Ensiklopediya: 55 ekin, 254 yorliq** (`backend/app/seed/catalog_more.py`): sabzavot, poliz, meva, rezavor,
  yong'oqmevali, don, dukkakli, texnik, yem-xashak, ko'katlar; har ekinda "sog'lom" + kasallik / zararkunanda /
  virus / parazit o'simlik (shumg'iya, zarpechak) / fiziologik buzilish (gommoz). Matnlar umumiy agronomik
  bilimlar asosida yozilgan qoralama — agronom tekshiruvi kerak. `SEED_DEMO=true` tegilmagan kontentni har ishga
  tushishda nashr qiladi (agronom o'zgartirganlariga tegmaydi). Ensiklopediyada toifa filtri.
- Gemini: yorliqlar soni `GEMINI_ENUM_MAX` (100) dan oshsa, javob sxemasida enum o'rniga yopiq ro'yxat prompt +
  server tekshiruvi ishlatiladi (juda katta enum rad etilishi mumkin).
- **Super admin** roli va paneli: barcha rol tekshiruvlaridan o'tadi; `python -m app.seed create-superadmin EMAIL`.
  - **Tizim:** versiya, DB holati/hajmi, Redis navbati (navbatda / xato / worker), AI dvigateli va kalitlar holati,
    pochta sozlamasi (maxfiy qiymatlarsiz) va test xat.
  - **Sozlamalar** (`app_settings`, `.env` dagi qiymat standart): yordam kontaktlari, to'lov havolasi, sayt bo'ylab
    e'lon (uz/ru), yangi ro'yxatdan o'tishni yopish, AI chat, umumiy komissiya, buyurtmani qabul qilish muddati,
    tashxis/chat limitlari. Qayta ishga tushirish shart emas.
  - **Audit jurnali** (`audit_log`): rol/holat o'zgarishi, foydalanuvchi yaratish, nashr, davolashni tasdiqlash/rad
    etish, analoglar, dorixona qarorlari va komissiya, mahsulotlar, nizolar, hisob-kitob, sozlamalar, eksport, test xat.
  - **CSV eksport** (Excel uchun UTF-8 BOM): foydalanuvchilar, tashxislar (shaxsiy ma'lumotsiz), buyurtmalar.
- Admin panel: grafikli **ko'rsatkichlar** (`GET /api/admin/analytics?days=7..180`): kunlik tashxislar (aniq / noaniq),
  yangi foydalanuvchilar, buyurtmalar, eng ko'p kasalliklar, natijalar, tumanlar, dvigatellar; har grafikda jadval
  ko'rinishi va klaviatura bilan ko'rish. Foydalanuvchini panelda yaratish (parolsiz, birinchi kirishda rozilik).
- **Dataset pipeline** (KORGON_DATASETS_TZ): `ml/datasets.yaml` manifest (tier A/B/C), `ml/taxonomy.csv`
  (`is_healthy`, `keep`), `docs/LICENSE_REVIEW.md`; `ml/scripts/fetch_datasets.py` (url/hf/kaggle/mendeley, md5,
  davom ettirish, litsenziya snapshoti, bloklangan domenlar hisoboti, qo'lda yuklash ko'rsatmalari),
  `verify_datasets.py`, `build_train_pool.py` (litsenziya darvozasi, field_test himoyasi, manbalararo dedup,
  guruhli train/val, lab = faqat pretrain, `rare` sinflar), avtomatik `ml/docs/DATASETS.md`. 28 ta test, CI'da.
  - Yuklash: Mendeley public API (litsenziya, versiya va har faylning sha256 si manbadan; augment arxivlari
    yuklanmaydi), git (sayoz klon + sparse), 8 ta parallel qismda Range bilan yuklash (Mendeley/S3 bitta ulanishga
    ~150 KB/s beradi), uzilishda davom ettirish, server erta yopgan ulanishni hajm bo'yicha aniqlash, chala zip'ni
    rad etish, `.rar` (bsdtar/7-Zip), Windows uchun uzun va taqiqlangan belgili nomlar.
  - Takror: dHash nomzodlari 64 px rangli nusxa bilan tasdiqlanadi (bir xil fondagi turli barglar takror emas);
    yorliq ziddiyatida faqat to'qnashgan rasmlar tashlanadi; guruh kaliti to'liq papka yo'li bo'yicha; "(n)" faqat
    asl fayl bor bo'lsa nusxa hisoblanadi; `labels.level` (kasallik/og'irlik papkalari).
  - **Manifest (egasi fayli kelmagani uchun Claude Code tuzdi):** 20 dataset — 16 tier A (CC0/CC BY 4.0, litsenziya
    manbadan o'qilgan), 2 tier B (PlantDoc, Plant Pathology 2020), 2 tier C (PlantWild, PlantSeg — CC BY-NC-ND).
  - **train_pool:** 15 ta tier A manbadan 41 998 rasm, 38 sinf (train 35 699 / val 6 299); 25 206 augment nusxa,
    1 246 takror va 814 yorliq ziddiyati olib tashlandi.
- **model v0.1** (`ml/train_head.py`, CPU): efficientnet_b0, muzlatilgan backbone + chiziqli bosh, 38 sinf;
  kalibrovka (T=0.46, ECE 0.21→0.007), ONNX eksport, backend `hybrid` rejimida ulangan. val dala qismi: accuracy 0.902,
  macro-F1 0.895 (optimistik; yakuniy raqam field_test bilan). `evaluate.py` endi val (dala/lab) oraliq
  ko'rsatkichlarini ham chiqaradi; `ml/scripts/train_status.py` — o'qitish holati va tugash vaqti.
- **AI Skaner: avval ekinni tanlash.** Fermer ekinni tanlasa, dvigatellar faqat shu ekin kasalliklari orasidan
  javob beradi (mahalliy model ehtimolni shu ekin bo'yicha shartli qiladi, lekin rasm boshqa ekinga o'xshasa ishonchni
  sun'iy oshirmaydi). Sahifa o'z modelimiz qaysi ekinlarni va qaysi kasalliklarni biladi, nimani hali bilmaydi —
  ochiq ko'rsatadi (`/api/config` → `model`). `diagnoses.crop_hint` (migratsiya `0004`), keshda ekin alohida kalit.
  val dala qismida: accuracy 0.905 → 0.914 (kartoshka 0.943 → 0.971).
- CherryLeaf-KG mahalliy atamalari ensiklopediyaga: "Monilioz (chirish)", yangi "Klyasterosporioz (teshik)" va
  "Xloroz (sarik)" (gilos) — jami 254 yorliq.

### O'zgartirildi
- Frontend nginx backend manzilini Docker DNS orqali qayta aniqlaydi: backend konteyneri qayta yaratilganda sayt "Server bilan aloqa yo'q" (502) holatiga tushmaydi.
- Admin endi admin/super admin rolini bera olmaydi va ularni o'zgartira olmaydi (`superadmin_required`).
- Panel orqali yaratilgan hisob birinchi kirishda rozilik beradi (`consent_required`).
- `ml/prepare.py` → `ml/scripts/build_train_pool.py`; `ml/data/{datasets.csv,taxonomy.csv,DATASETS.md}` o'rniga
  `ml/datasets.yaml`, `ml/taxonomy.csv`, `ml/docs/DATASETS.md`. `train.py --purpose pretrain|finetune`.
- Migratsiya `0003_superadmin`. Testlar: backend 123, frontend 16, ML 28, e2e 9 (+3 mobil o'tkazildi).
- Backend testlari tezlashdi (katalog bir marta seed qilinadi, har test nusxadan boshlanadi): 75 s → 18 s.

## 0.3.0 — 2026-12-02

### Qo'shildi
- **Gemini kalitlari to'plami** (`engines/keypool.py`): `GEMINI_API_KEY` (asosiy, pullik loyiha) + `GEMINI_API_KEYS`
  (zaxira). Limitga yetgan kalit Google'ning `retryDelay` vaqtiga (kunlik limitda 1 soatga), yaroqsiz kalit 1 soatga
  chetga olinadi va keyingi kalit ishlatiladi; 5xx da shu kalit bilan qayta urinish. Har kalitning o'z RPM limiti.
  Holat Redis'da (backend, worker, bot uchun umumiy). Tashxis va chat bir xil mantiqdan foydalanadi.
  Admin panelda kalitlar holati (`#1 …abcd`, kalitning o'zi hech qayerda ko'rsatilmaydi/loglanmaydi).
- **Haqiqiy pochta (Gmail SMTP)** sozlamasi: `smtp.gmail.com:587` STARTTLS, App password bo'shliqlari olib tashlanadi,
  `From` login qilingan manzildan olinadi; SMTP xatolari sabab bo'yicha (`auth_failed`, `connection_failed`, `rejected`).
- `python -m app.mail_test <email>` — sozlamani haqiqiy test xat bilan tekshiradi va xatoni o'zbekcha tushuntiradi.
- Ishga tushishda ogohlantirish: SMTP login/parol yoki Gemini kaliti bo'sh bo'lsa.

### O'zgartirildi
- `.env.example` endi haqiqiy rejimda: Gmail SMTP, `OTP_DEV_ECHO=false`, Mailpit o'chiq (lokal sinov rejimi izohda).
- Testlar: backend 109 ta.

## 0.2.0 — 2026-12-02

Egasi qarori (2026-12-01): ro'yxatdan o'tish va kirish **faqat email** orqali, emailga 6 xonali kod yuboriladi
(TZ M1 dagi telefon + SMS o'rniga).

### O'zgartirildi
- Kirish: `POST /api/auth/otp/request {email}` → xatga kod; `POST /api/auth/otp/verify {email, code, consents}`.
  Kod HMAC bilan xeshlanadi, 10 daqiqa amal qiladi, 5 ta urinish; rate limit — manzilga 1/daqiqa va IP'ga 20/soat;
  xat yuborilmasa kod bekor qilinadi; API email ro'yxatdan o'tgan-o'tmaganini oshkor qilmaydi.
- `users.email` (unique) qo'shildi; `users.phone` endi ixtiyoriy kontakt (unique emas) — profilda tahrirlanadi,
  buyurtmada yetkazib berish uchun ishlatiladi (`phone_required`). Migratsiya `0002_email_login`.
- Telegram bot hisobni email va kod orqali bog'laydi (web bilan bitta umumiy qoidalar — `services/otp.py`).
- Dev foydalanuvchilar: `admin@korgon.test`, `agronom@korgon.test`, `dorixona@korgon.test`, `fermer@korgon.test`.
- `create-admin` endi email qabul qiladi.

### Qo'shildi
- `core/mailer.py`: SMTP (starttls / ssl / none) va konsol rejimi; o'zbekcha + ruscha xat (matn + HTML, kuzatuvsiz).
- Lokal pochta qutisi **Mailpit** (`COMPOSE_PROFILES=dev`, http://localhost:8025) va login oynasida "Xatni ko'rish" havolasi.
- Testlar: backend 92 ta, e2e kodni haqiqiy xatdan (Mailpit API) o'qiydi.

### Olib tashlandi
- SMS (Eskiz) moduli va `SMS_PROVIDER`, `ESKIZ_*` sozlamalari.

## 0.1.0 — 2026-12-01

TZ v1.1 bo'yicha birinchi to'liq versiya. Stek: A varianti (egasi tasdiqlagan) — frontend React + Vite saqlandi,
backend FastAPI + PostgreSQL + Redis yangidan qurildi.

### Qo'shildi
- **Backend** (`backend/`): FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16, Redis + RQ navbat, `docker compose`.
- **M1** telefon + SMS OTP (dev: konsol), JWT, 4 rol, sanasi bilan rozilik, profil (viloyat, tuman, ekinlar, xo'jalik turi).
- **M2** gibrid tashxis: `DiagnosisEngine` interfeysi, `GeminiEngine` (yopiq ro'yxat, JSON schema, 1 marta qayta urinish,
  429 da eksponensial kutish, global RPM limiti), `LocalEngine` (ONNX, CPU), `HybridEngine` (TZ 4.5 marshrutlash),
  SHA-256 kesh, EXIF tozalash, sifat tekshiruvi, 1–5 rasm, 0.60/0.85 chegaralar `config.py` da.
- **M3** ensiklopediya: 6 ekin, 25 kasallik + "sog'lom" sinflar (draft), lotin/kirill/rus qidiruvi.
- **M4** tavsiyalar: faqat `approved`, kimyoviy uchun `registry_no` + yorliqdagi doza majburiy, ogohlantirish matni,
  tomorqa/fermer filtri.
- **M5** tarix, **M6** agronom paneli (ko'rik navbati, baholash, ensiklopediya va tavsiyalarni tahrirlash/tasdiqlash, analoglar).
- **M7** Toshkent viloyati tumanlari bo'yicha xavf xaritasi (kasallik × tuman × hafta).
- **M8** Telegram bot (ixtiyoriy, `--profile bot`).
- **MVP-2** agrodorixona (`PHARMACY_ENABLED`): ariza va admin tekshiruvi, litsenziya muddati nazorati, katalog
  (`registry_no` majburiy), CSV import, yetkazish zonalari, buyurtma holatlari va `order_events`, zaxirani band qilish,
  15 daqiqada javob bermasa avtomatik rad etish va muqobil takliflar, COD, komissiya, haftalik hisob-kitob, nizolar, baholar.
- **Admin panel**: foydalanuvchilar/rollar, pilot KPI, dorixonalar, mahsulotlar, nizolar, hisob-kitob.
- **ML pipeline** (`ml/`): litsenziya filtri, taxonomy, dedup, guruh bo'yicha bo'linish, field_test izolyatsiyasi,
  o'qitish, kalibrovka, baholash hisoboti, ONNX eksport + model kartasi.
- **i18n**: o'zbek (lotin), o'zbek (kirill, avtomatik transliteratsiya), rus.
- Testlar: backend 64 ta (pytest), frontend unit (Vitest), e2e (Playwright). CI: GitHub Actions.

### O'zgartirildi / olib tashlandi
- Gemini endi faqat backend orqali chaqiriladi; Vercel funksiyalari olib tashlandi.
- AI endi dori va doza yozmaydi; kodga qattiq yozilgan dorilar va narxlar o'chirildi.
- localStorage'dagi paywall va "Demo reset" olib tashlandi.
- Oldingi egasining kontaktlari, to'lov havolasi va asossiz da'volar (98% aniqlik va h.k.) olib tashlandi;
  kontaktlar `.env` orqali sozlanadi.
- Tailwind CDN o'rniga build'ga ulandi; zaif paketlar yangilandi (vite, react-router 7, vitest 5).
