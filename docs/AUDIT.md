# Ko'rg'on AI — mavjud kod auditi (TZ v1.1, 0-bosqich)

**Sana:** 2026-12-01
**Repozitoriy:** `github.com/abdulazizDevop/qorgon`, `main`, commit `d340a65` (2026-05-19), jami 24 commit
**Holat:** egasi 2026-12-01 da tasdiqladi — A varianti tanlandi (frontend saqlandi, backend FastAPI + PostgreSQL + Redis). Bajarilgan ishlar: `CHANGELOG.md`, qolgan xavflar: `docs/RISKS.md`.

---

## 0. Qisqa xulosa

1. **Hozirgi kod — demo/pitch versiyasi.** U React + Vite asosidagi bitta sahifali ilova (SPA) va Gemini'ni chaqiradigan ikkita Vercel funksiyasidan iborat. **Backend, ma'lumotlar bazasi, autentifikatsiya, testlar va Docker yo'q.** Ensiklopediya, dorilar va xarita ma'lumotlari kod ichiga qattiq yozilgan.
2. **Build ishlaydi:** `npm run build` va `tsc --noEmit` xatosiz o'tadi. Tashxis Gemini orqali ishlaydi (kod bo'yicha; jonli chaqiruvni kalitsiz tekshira olmadim).
3. **Kritik xavf (xavfsizlik):** 2026-05-19 gacha Gemini kaliti brauzerga yuboriladigan JS bundle'ga joylangan edi. O'sha davrda ishlatilgan kalitni **oshkor bo'lgan deb hisoblash va almashtirish kerak**.
4. **Kritik xavf (agronomik xavfsizlik):** tashxis natijasida kimyoviy vosita va dozani **Gemini o'zi yozadi**. Bundan tashqari, kodda 7 ta dori dozasi bilan yozilgan: ularda `registry_no` yo'q va agronom tasdig'idan o'tmagan. Bu TZ 10-bo'limidagi 1–5-qoidalarga zid. Sayt jonli bo'lsa, bu qismlarni darhol yashirish kerak.
5. **TZ modullari:** M2 va M3 qisman bor, M7 demo stub. M1, M4, M5, M6 va M8 umuman yo'q. Agrodorixona — faqat demo: buyurtma shaxsiy Telegram akkauntga matn sifatida ketadi.
6. **Stek bo'yicha tavsiya:** frontend (React + Vite + TS) saqlanadi. TZ dagi backend (FastAPI + PostgreSQL + Redis) yangidan quriladi, chunki hozir backend umuman yo'q. Next.js ga ko'chirish tavsiya etilmaydi (8-bo'lim).

**Sizdan tasdiq kerak bo'lgan qarorlar ro'yxati 9-bo'limda.**

---

## 1. Repozitoriy tuzilmasi

```
.
├── App.tsx               routing (react-router) va tahlil oqimi holati
├── index.html            kirish nuqtasi (Tailwind CDN, eski importmap qoldig'i)
├── index.tsx, index.css
├── types.ts              AnalysisResult, HealthStatus, UserRole, RiskLevel
├── api/                  Vercel Edge Functions — yagona server qismi
│   ├── _shared.ts        CORS / origin tekshiruvi, xotiradagi rate limit
│   ├── analyze.ts        POST /api/analyze → Gemini vision
│   └── chat.ts           POST /api/chat    → Gemini chat
├── services/
│   ├── geminiService.ts  /api/analyze ga fetch
│   ├── chatStore.ts      chat holati, localStorage
│   ├── medicineStore.ts  7 ta dori (kodda) + kalit so'z bo'yicha moslash
│   └── usageTracker.ts   bepul tahlil hisoblagichi (localStorage)
├── components/           20 ta UI komponent (~4 200 qator)
├── public/               favicon, 6 ta mahsulot rasmi, 4 ta demo rasm (AI generatsiya qilgan)
├── generate_assets.mjs   demo rasmlarni Gemini bilan yaratish skripti
├── vercel.json, vite.config.ts, tsconfig.json, package.json
└── .claude/memory.md     oldingi dasturchining eslatmasi (eskirgan)
```

**Sahifalar (route'lar):** `/` (landing: bozor statistikasi, taqqoslash, tariflar, yo'l xaritasi, FAQ), `/analyzer` (+ `/loading`, `/result`, `/error`), `/paywall`, `/map`, `/database`, `/pharmacy`, `/agronom`, `/auth` (demo).

### 1.1. Ishga tushirish buyruqlari

| Buyruq | Nima qiladi | Tekshiruv natijasi |
|---|---|---|
| `npm ci` | 261 paketni o'rnatadi | ✅ 30 soniya, 20 ta zaiflik haqida ogohlantirish (6-bo'lim) |
| `npm run dev` | Vite dev server, port 3000, `0.0.0.0` | Faqat frontend ishlaydi; `/api` yo'q, shuning uchun tahlil va chat xato beradi |
| `vercel dev` | Frontend + `/api` funksiyalari | Vercel CLI va `.env` kerak; **tekshirilmadi** (CLI ham, kalit ham yo'q) |
| `npm run build` | `dist/` ni yig'adi | ✅ 7,4 s, bitta JS fayl 712 kB (gzip 209 kB) |
| `npm run preview` | `dist/` ni ko'rsatadi | `/api` ishlamaydi |
| `npx tsc --noEmit` | Tiplarni tekshiradi | ✅ xatosiz (`package.json` da alohida skript sifatida yo'q) |
| `node generate_assets.mjs` | Demo rasmlarni Gemini bilan yaratadi | Ishga tushirilmadi |

### 1.2. `.env` o'zgaruvchilari

| O'zgaruvchi | Qayerda ishlatiladi | Izoh |
|---|---|---|
| `GEMINI_API_KEY` | `api/analyze.ts`, `api/chat.ts`, `generate_assets.mjs` | Faqat serverda ✅ |
| `API_KEY` | `generate_assets.mjs` | `GEMINI_API_KEY` bo'lmasa zaxira sifatida |

Boshqa o'zgaruvchi yo'q. Quyidagilar kodga qattiq yozilgan, ammo sozlanadigan bo'lishi kerak: Gemini model nomi, ruxsat etilgan domenlar, rate limit qiymatlari, bepul tahlil limiti (`3`), Telegram akkaunt nomi, to'lov havolasi.

### 1.3. Deploy

`vercel.json` Vercel uchun sozlangan. `api/_shared.ts` dagi ruxsat etilgan domenlar ro'yxatiga qaraganda, sayt `qorgon.fyndz.uz` da joylashgan. Jonli saytni tekshirmadim.

---

## 2. Modullar holati

### 2.1. TZ modullari bo'yicha

| Modul | Holat | Izoh |
|---|---|---|
| M1. Foydalanuvchilar va rollar | **Yo'q** | Autentifikatsiya yo'q. Rol doim `FARMER` (`App.tsx:22`); `/auth` sahifasida faqat "Kirish (Demo)" tugmasi bor. Kodda 3 ta rol (`Admin/Farmer/Regular User`), TZ da esa 4 ta. Rozilik olinmaydi. |
| M2. Tashxis | **Qisman** | Bitta rasm bilan Gemini orqali ishlaydi. Yo'q: yopiq kasalliklar ro'yxati, top-3, 0.60 chegarasi, kesh, navbat, EXIF tozalash, rasm sifatini tekshirish, dvigatel va versiyani saqlash. |
| M3. Ensiklopediya | **Qisman (statik)** | 12 ta ekin kod ichida (`components/Database.tsx:13`). Kasalliklar faqat nom ko'rinishida — belgilar, sabablar, mavsum yo'q. Faqat o'zbek (lotin) tilida, `draft → published` holati yo'q. Qidiruvda xato bor (5-bo'lim, O5). |
| M4. Davolash tavsiyasi | **Yo'q** (TZ ga zid holat bor) | Tavsiyani Gemini yozadi, kimyoviy vosita ham shu yerda. 7 ta dori dozasi bilan kodda, `registry_no` va tasdiq yo'q (`services/medicineStore.ts:18`). |
| M5. Tarix | **Yo'q** | Natija faqat React xotirasida turadi, sahifa yangilansa yo'qoladi. |
| M6. Agronom paneli | **Yo'q** | — |
| M7. Hududiy xavf xaritasi | **Stub (demo)** | 13 ta viloyat, raqamlar to'qima, "Demo ma'lumot" belgisi bor (`components/GreenMap.tsx:8`). TZ esa Toshkent viloyati tumanlarini talab qiladi. |
| M8. Telegram bot | **Yo'q** | — |
| MVP-2. Agrodorixona | **Demo** | Katalogda 7 ta mahsulot. Buyurtma — shaxsiy Telegram akkauntga oldindan to'ldirilgan xabar (`components/OrderModal.tsx:5`). Backend, dorixona, ombor, buyurtma holatlari va `PHARMACY_ENABLED` flag yo'q. |

### 2.2. Kodda bor, lekin TZ da yo'q modullar

| Modul | Holat | Izoh |
|---|---|---|
| AI Agronom chat (`/agronom`) | Ishlaydi | Gemini bilan erkin suhbat, tarix localStorage da saqlanadi. Dori va doza haqida erkin maslahat beradi — bu TZ 10-bo'limiga zid. |
| Paywall + tariflar | Demo | 3 ta bepul tahlil localStorage orqali hisoblanadi. To'lov `tirikchilik.uz` havolasi orqali, lekin obunani faollashtiradigan kod yo'q. |
| Landing (marketing) | Ishlaydi | Tekshirilmagan raqamlar bor (5-bo'lim, O8). |
| i18n | Yo'q | Barcha matnlar kod ichida, faqat `uz-Latn`. |
| Testlar / lint / CI / Docker | Yo'q | — |

---

## 3. Hozirgi AI qanday ishlaydi

```
Brauzer (UploadZone): fayl → base64. O'lcham o'zgartirilmaydi, EXIF/GPS saqlanib qoladi.
  → POST /api/analyze { image }
  → Vercel Edge Function: origin tekshiruvi, IP bo'yicha soatiga 20 ta
  → Gemini "gemini-2.5-flash" (generateContent, responseSchema bilan JSON)
  → JSON o'zgartirilmasdan brauzerga qaytariladi
  → AnalysisResult: kasallik nomi (erkin matn) 7 ta dori ichidan kalit so'z bo'yicha moslanadi
```

- **O'z model fayli yo'q.** ML kodi ham, dataset ham yo'q.
- **Tashqi API:** Google Gemini, SDK `@google/genai` ^1.38.0.
- **Model nomlari kodda yozilgan:** `gemini-2.5-flash` (`api/analyze.ts:80`, `api/chat.ts:82`). `gemini-3.1-flash-image-preview` (`generate_assets.mjs:27`) faqat demo rasmlarni yaratish uchun ishlatiladi.
- **Prompt** kod ichida, o'zbek tilida va versiyasiz (`api/analyze.ts:6-22`).
- **Javob sxemasi:** `plant, status, disease_name, confidence ("85%" ko'rinishidagi matn), symptoms[], treatment[], prevention[], risk_level`. Qiymatlar `enum` bilan cheklanmagan.

### 3.1. TZ talablari bilan solishtirish

| TZ talabi | Hozirgi holat |
|---|---|
| `DiagnosisEngine` interfeysi, `DIAGNOSIS_ENGINE` | Yo'q — Gemini to'g'ridan-to'g'ri chaqiriladi |
| Model nomi `GEMINI_MODEL` da | Kodga yozilgan |
| Yopiq kasalliklar ro'yxati, `unknown` | Erkin matn |
| Strukturalangan JSON | ✅ Bor (lekin `enum` yo'q) |
| Gemini'dan dori/doza so'ralmasin | Prompt aynan kimyoviy tavsiya so'raydi (`api/analyze.ts:19`) |
| Prompt versiyasi | Yo'q |
| 429 → navbat, backoff, SHA-256 kesh | O'zining 429 limiti bor. Gemini 429 qaytarsa → foydalanuvchiga 500 va xom xato matni. Navbat va kesh yo'q. |
| EXIF olib tashlash, rozilik | Yo'q |
| Ishonch < 0.60 → "aniq emas" | Chegara yo'q. Ishonchni model o'zi foiz qilib yozadi, kalibrlanmagan. |
| `engine, engine_version, latency_ms, …` saqlash | Saqlanmaydi (DB yo'q) |

**Qayta ishlatsa bo'ladigan qismlar:** `responseSchema` yondashuvi, o'zbekcha prompt matni (boshlang'ich variant sifatida), "o'simlik emas" holatini qayta ishlash, xato ekranlari (`ErrorView`), kamera orqali rasm olish (`UploadZone`).

---

## 4. Ma'lumotlar bazasi

**DB yo'q.** Serverda hech narsa saqlanmaydi: Vercel funksiyalari holatsiz, rate limit esa faqat xotiradagi `Map` da turadi.

| Ma'lumot | Joyi | Hajmi |
|---|---|---|
| Ekinlar ensiklopediyasi | `components/Database.tsx:13` (`PLANT_DB`) | 12 ekin, ~35 ta kasallik nomi |
| Dorilar | `services/medicineStore.ts:18` (`MEDICINES`) | 7 ta |
| Hududlar bo'yicha xavf | `components/GreenMap.tsx:8` (`UZ_REGIONS`) | 13 ta (demo) |
| Tariflar | `components/Pricing.tsx` | 4 ta |

**Brauzerdagi localStorage kalitlari:** `korgon_ai_chats` (chat tarixi), `korgon_scan_count` (tahlillar hisoblagichi).

---

## 5. Xatolar va xavfsizlik muammolari

**Daraja:** K — kritik, Y — yuqori, O — o'rta, P — past.

| # | Daraja | Muammo | Joy | Taklif |
|---|---|---|---|---|
| K1 | Kritik | **Gemini kaliti oshkor bo'lgan.** 2026-05-19 gacha kalit `define` orqali brauzer bundle'iga yozilgan, ya'ni saytni ochgan har kim uni ko'ra olgan. Hozirgi kodda va git tarixida haqiqiy kalit yo'q, faqat namuna qiymati bor. | `vite.config.ts` (commit `d340a65` dan oldingi versiya) | O'sha davrda ishlatilgan kalitni Google AI Studio'da o'chirib, yangisini yaratish (buni egasi qiladi) |
| K2 | Kritik | **AI kimyoviy vosita va doza yozadi.** Kodda 7 ta dori dozasi bilan, `registry_no` va agronom tasdig'isiz; ular kasallik nomiga kalit so'z bo'yicha moslanib, "Buyurtma" tugmasi bilan ko'rsatiladi. | `api/analyze.ts:19`, `services/medicineStore.ts:18-138, 156` | Sayt jonli bo'lsa: AI yozgan davolash bo'limini va dori tavsiyalarini darhol yashirish. Keyin M4 ga o'tish. |
| Y1 | Yuqori | **`/api` amalda ochiq.** Origin tekshiruvi har qanday `*.vercel.app` domenini qabul qiladi (u yerda istalgan odam sayt ocha oladi). `Origin` sarlavhasini brauzerdan tashqari so'rovda (masalan, curl) soxtalashtirish mumkin. Rate limit har bir instansiyaning xotirasida, cold start'da nolga tushadi. Natijada begona odam Gemini kvotasini sarflab qo'yishi mumkin. | `api/_shared.ts:11, 32` | Aniq domenlar ro'yxati qoldirish. Yangi backend'da: autentifikatsiya, Redis'da foydalanuvchi bo'yicha limit (TZ 9-bo'lim) |
| Y2 | Yuqori | **Rasm EXIF/GPS bilan, rozilik so'ralmasdan Gemini'ga yuboriladi.** Bepul tarifda yuborilgan ma'lumot Google mahsulotlarini yaxshilashga ishlatilishi mumkin (TZ 4.4). | `components/UploadZone.tsx`, `api/analyze.ts:83` | EXIF ni serverda olib tashlash, ro'yxatdan o'tishda rozilik olish |
| Y3 | Yuqori | **Buyurtmadagi shaxsiy ma'lumotlar** (ism, telefon, manzil) kodda yozilgan shaxsiy Telegram akkauntga (`@AbdulazizAlimov`) matn ko'rinishida ketadi. Tizimda yozuv qolmaydi, rozilik olinmaydi. Xuddi shu akkaunt yana 6 joyda kontakt sifatida ko'rsatilgan. | `components/OrderModal.tsx:5, 48`, `Footer.tsx`, `FAQ.tsx`, `Pricing.tsx`, `LaunchRoadmap.tsx` | Egasi akkaunt kimniki ekanini tasdiqlashi kerak (9-bo'lim). MVP-2 da buyurtmalar backend'ga yoziladi. |
| Y4 | Yuqori | **Gemini'ning xom xato matni foydalanuvchiga ko'rsatiladi** (ichki tafsilotlar ochiladi). TZ 4.3 bunga ruxsat bermaydi. | `api/analyze.ts:131`, `api/chat.ts:112` | Umumiy xabar qaytarish, tafsilotni faqat log'ga yozish |
| O1 | O'rta | **Paywall'ni chetlab o'tish oson** (localStorage). "Demo reset" tugmasi hammaga ko'rinadi. To'lovdan keyin obunani faollashtiradigan kod yo'q — pul to'lagan foydalanuvchi avtomatik hech narsa olmaydi. | `services/usageTracker.ts`, `components/Paywall.tsx:119` | Qaror kerak (9-bo'lim) |
| O2 | O'rta | Tarif sahifasida "Kuniga 2 ta rasm tahlili" deb yozilgan, kod esa jami 3 ta tahlilga ruxsat beradi va kunlik hisoblamaydi. | `components/Pricing.tsx:28`, `services/usageTracker.ts:2` | Bitta qiymatga keltirish |
| O3 | O'rta | Brauzer 5 MB gacha faylni o'tkazadi, server esa base64 ko'rinishida 6 MB gacha (~4,5 MB fayl) qabul qiladi. 4,5–5 MB fayllar 413 xatosini oladi. Rasm siqilmaydi, telefon rasmlari esa ko'pincha katta. | `components/UploadZone.tsx:50`, `api/analyze.ts:24` | Rasmni brauzerda kichraytirish (masalan, 1600 px, JPEG) |
| O4 | O'rta | PNG/WebP fayllar ham `image/jpeg` turi bilan yuboriladi. | `api/analyze.ts:83` | Haqiqiy MIME turini aniqlash yoki rasmni JPEG ga o'girish |
| O5 | O'rta | **Ensiklopediya qidiruvi oddiy apostrof (`'`) bilan ishlamaydi:** "bug'doy", "o'rik", "g'o'za", "makkajo'xori" topilmaydi, chunki ma'lumotda `ʻ` belgisi ishlatilgan. Tekshirilgan. | `components/Database.tsx:34` | Qidiruvda apostroflarni bir xil ko'rinishga keltirish (`medicineStore.ts` dagi `normalize` kabi) |
| O6 | O'rta | Tashxis natijasi sahifa yangilanganda yo'qoladi. | `App.tsx` | M5 (DB) |
| O7 | O'rta | Tailwind production'da CDN dagi "play" skripti orqali yuklanadi. `tailwindcss` v4 paketi o'rnatilgan, lekin konfiguratsiyasi yo'q; `index.css` dagi v3 direktivalari hech narsa qilmaydi. Sayt dizayni har safar tashqi CDN ga bog'liq. | `index.html:28`, `index.css` | Tailwind'ni build jarayoniga ulash |
| O8 | O'rta | **Tekshirilmagan da'volar:** "98% Aniqlikda topildi", "3.2 soniya", "100+ Sertifikatlangan Dori Vositalari" (katalogda esa 7 ta). Xaritada "AI Prognoz • Aprel 2026" degan to'qima prognoz bor. TZ oldindan aniqlik raqamini va'da qilmaslikni talab qiladi. | `components/Landing.tsx:146, 167`, `AgroPharmacy.tsx:49`, `GreenMap.tsx:243` | Olib tashlash yoki "demo" deb aniq belgilash |
| O9 | O'rta | Vite dev server `0.0.0.0` da ochiladi va Vite versiyasida ma'lum zaifliklar (path traversal) bor. Natijada ishlab chiqish paytida lokal tarmoqdagi boshqa qurilmalar kompyuterdagi fayllarni o'qishi mumkin. | `vite.config.ts:9` | `localhost` qilish, Vite'ni yangilash |
| P1 | Past | Gemini model nomi kodga yozilgan (TZ 4.3 ga zid). | `api/analyze.ts:80`, `api/chat.ts:82` | `GEMINI_MODEL` |
| P2 | Past | `index.html` da qoldiqlar bor: ishlatilmaydigan `esm.sh` importmap va takrorlangan `<script>` teglari. | `index.html:72, 87-88` | Tozalash |
| P3 | Past | `og-image.png` ga havola bor, lekin fayl yo'q — ijtimoiy tarmoqlarda havola rasmsiz chiqadi. | `index.html:19, 27` | Faylni qo'shish |
| P4 | Past | JS bitta 712 kB faylga yig'iladi — sekin internetda sayt sekin ochiladi. | build | Sahifalar bo'yicha bo'lib yuklash (code splitting) |
| P5 | Past | `Layout` komponenti import qilingan, lekin ishlatilmaydi. HTML sahifalar uchun xavfsizlik sarlavhalari (CSP, HSTS) yo'q. | `App.tsx`, `vercel.json` | Tozalash, sarlavhalarni qo'shish |
| P6 | Past | Testlar, lint, CI, Docker yo'q. | — | 1-bosqich |

**TZ 2.5 dagi savollarga qisqa javob:** hozirgi kodda kalit yozilmagan ✅ (lekin K1 ga qarang). Parollar yo'q, chunki autentifikatsiyaning o'zi yo'q. Ochiq endpointlar ikkita: `/api/analyze` va `/api/chat`, ikkalasi ham autentifikatsiyasiz (Y1).

---

## 6. Bog'liqliklardagi zaifliklar (`npm audit`)

Jami 20 ta: 2 ta kritik, 9 ta yuqori, 8 ta o'rta, 1 ta past. Hammasi uchun tuzatish mavjud.

- **To'g'ridan-to'g'ri o'rnatilgan paketlar:** `vite` (dev server'da path traversal), `postcss`, `react-router-dom` (open redirect).
- **Kritiklari bilvosita:** `protobufjs` (`@google/genai` orqali keladi), `cross-spawn` (ishlab chiqish vositalari).

Taklif: 1-bosqichda `npm audit fix`, keyin build qayta tekshiriladi.

---

## 7. Huquqshunos ro'yxatiga qo'shimcha (TZ 8-bo'lim)

1. **Ma'lumotlarni lokalizatsiya qilish.** Mening tushunishimcha, 2021 yildagi o'zgartirishdan keyin "Shaxsiy ma'lumotlar to'g'risida"gi qonun O'zbekiston fuqarolarining shaxsiy ma'lumotlarini O'zbekistondagi serverlarda saqlashni talab qiladi. **Buni huquqshunos tasdiqlashi kerak.** Bu xosting tanloviga to'g'ridan-to'g'ri ta'sir qiladi: Vercel xorijda, telefon, manzil va rasmlar saqlanadigan DB esa qayerda turishi kerakligi shundan kelib chiqadi.
2. **Rasm litsenziyalari.** Ensiklopediyadagi 4 ta rasm Unsplash+ (premium) to'plamidan to'g'ridan-to'g'ri havola qilingan (`plus.unsplash.com/premium_photo-…`). Premium rasmlarga alohida litsenziya kerak bo'lishi mumkin. `public/images/` dagi mahsulot qadoqlari rasmlarining manbasi noma'lum.
3. **Brend nomlari.** Haqiqiy mahsulot nomlari (Topaz, Karate, Ridomil Gold MZ va boshqalar) to'qima narx, reyting va "Ko'p sotilgan" belgilari bilan ko'rsatilgan.
4. **Demo rasmlar AI generatsiya qilgan.** `public/demo-samples/` dagi 4 ta rasmni `generate_assets.mjs` Gemini orqali yaratgan, ular haqiqiy holat emas. Ularni real holat sifatida ko'rsatmaslik kerak va **hech qachon `train` yoki `field_test` to'plamiga qo'shmaslik kerak**.

---

## 8. Stek bo'yicha tavsiya

TZ: "Mavjud stek ishlayotgan bo'lsa, uni saqlang." Hozir ishlayotgani faqat frontend. Backend qatlami umuman yo'q, TZ esa DB, OTP, navbat, kesh, ONNX, agronom paneli va dorixona tizimini talab qiladi. Bularning hech birini Vercel Edge funksiyalarida qulay qurib bo'lmaydi.

| Variant | Mazmuni | Afzalligi | Kamchiligi |
|---|---|---|---|
| **A (tavsiya)** | Frontend React + Vite + TS bo'lib qoladi, mavjud UI qayta ishlatiladi. Backend TZ bo'yicha yangidan quriladi: FastAPI + PostgreSQL 16 + Redis/RQ, `docker compose`. `/api` funksiyalari yangi `/diagnose` ishga tushguncha vaqtincha qoladi. | Mavjud UI (~4 200 qator) saqlanadi. ML (PyTorch/ONNX) va backend bitta tilda (Python) bo'ladi. TZ dagi backend qismi o'zgarmaydi. | Ikki til (TS + Python) — lekin ML sabab bu baribir muqarrar |
| B | TZ ni so'zma-so'z bajarish: frontend Next.js ga ko'chiriladi | TZ bilan to'liq mos | 1–2 hafta qo'shimcha ish foydalanuvchiga yangi foyda bermaydi. Ilova login ortida ishlaydi, shuning uchun SSR/SEO faqat landing sahifasi uchun kerak. |
| C | Backend ham TypeScript'da (Node) | Bitta til | ML pipeline baribir Python'da. ONNX inference uchun ikki xil runtime kerak bo'ladi. TZ dan uzoqlashadi. |

**Tavsiyam: A.** Xosting joyi 7.1-banddagi huquqshunos javobiga qarab tanlanadi.

---

## 9. Egasi tasdiqlashi kerak bo'lgan qarorlar

1. **Stek:** A / B / C (8-bo'lim)?
2. **Gemini kaliti (K1):** eski kalit almashtirildimi? Buni siz Google AI Studio'da qilasiz.
3. **Shoshilinch xavfsizlik tuzatishi.** Agar `qorgon.fyndz.uz` jonli bo'lsa, 1-bosqichdan oldin hozirgi kodga kichik tuzatish kiritishga ruxsat berasizmi? Tarkibi: AI yozgan kimyoviy tavsiyalar va dori tavsiyalarini yashirish (K2), origin ro'yxatini toraytirish (Y1), xom xatolarni yashirish (Y4), "Demo reset" tugmasini olib tashlash. Stek o'zgarmaydi.
4. **AI Agronom chat** TZ da yo'q va erkin dori/doza maslahati beradi. Qaysi variant: (a) qoldirib, cheklash — doza va mahsulot nomi bermaydi, tasdiqlangan tavsiyaga yo'naltiradi; (b) M4 tayyor bo'lguncha yashirish; (c) butunlay olib tashlash?
5. **Paywall va tariflar** (3 ta bepul tahlil, tirikchilik.uz) MVP-1 da yo'q. Qoldirilsinmi, yashirilsinmi?
6. **Telegram `@AbdulazizAlimov`:** bu kimning akkaunti? Buyurtmalar va kontakt havolalari qaysi akkauntga yo'naltirilsin?
7. **Repozitoriy egaligi:** kod `abdulazizDevop` akkauntida turibdi. Kod va intellektual mulk kimga tegishli, yangi ish qaysi repozitoriyga push qilinadi (fork, yangi repo yoki tashkilot akkaunti)?
8. **Mavjud demo kontent** (12 ta ekin, 7 ta dori): agronom ko'rib chiqishi uchun `draft` sifatida DB ga ko'chirilsinmi yoki tashlab yuborilsinmi?
9. **Xarita (M7):** 13 viloyatli demo o'rniga Toshkent viloyati tumanlari bo'yicha stub qilinsinmi?

---

## 10. Tasdiqdan keyingi qadam (A varianti uchun, 1-bosqich)

1. (3-qarorda ruxsat berilsa) hozirgi kodga shoshilinch xavfsizlik tuzatishi.
2. Tuzilma: `frontend/` (hozirgi kod ko'chiriladi), `backend/` (FastAPI), `ml/`, `docs/`.
3. `docker-compose.yml`: postgres, redis, backend, frontend. Bitta `docker compose up` bilan ishga tushadi.
4. SQLAlchemy 2 + Alembic, birinchi migratsiya (users, consents, crops, diseases, diagnoses). Telefon + OTP (dev'da OTP konsolga chiqadi), JWT, rollar.
5. CI: lint va test (pytest, Vitest), `npm audit fix`.
6. `CHANGELOG.md` va 1-bosqich hisoboti.

---

### Tekshirilgan va tekshirilmagan narsalar

- **Tekshirildi:** barcha manba fayllar o'qildi; `npm ci`, `npm run build`, `tsc --noEmit`, `npm audit`; git tarixi (24 commit) kalitlarga tekshirildi; `dist/` da kalit yo'qligi; qidiruvdagi apostrof xatosi.
- **Tekshirilmadi:** Gemini'ga jonli chaqiruv (kalit yo'q), `vercel dev`, jonli sayt (`qorgon.fyndz.uz`), Vercel'dagi env sozlamalari.
