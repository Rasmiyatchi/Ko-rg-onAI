# Xavflar va ochiq masalalar

Har bir bandda: nima xavf, hozir nima qilingan, ishga tushirishdan oldin nima qilish kerak.

## 1. Gemini bepul tarifi va ma'lumotlar maxfiyligi (TZ 4.4)

- **Xavf:** Google bepul tarifda yuborilgan ma'lumotdan o'z mahsulotlarini yaxshilash uchun foydalanishi mumkin; pullik tarifda bunday emas.
- **Qilingan:** ro'yxatdan o'tishda foydalanuvchidan rozilik olinadi (sanasi bilan saqlanadi). Rasmdan EXIF/GPS olib tashlanadi (backend'da ham, brauzerda ham). Gemini'ga ism, email va telefon yuborilmaydi.
- **Kerak:** pullik foydalanuvchilar paydo bo'lishidan **va** ommaviy ishga tushirishdan oldin Gemini pullik tarifiga o'tish. Qaysi chegarada o'tishni egasi belgilaydi (TZ 13.5).

## 1a. Bir nechta Gemini kaliti (egasi qarori, 2026-12-02)

- Tizim `GEMINI_API_KEY` + `GEMINI_API_KEYS` ro'yxatini tartib bilan ishlatadi: kalit limitga yetsa (429) yoki yaroqsiz
  bo'lsa, keyingisiga o'tadi; holati admin panelda.
- **Google limitlarni kalit emas, loyiha bo'yicha hisoblaydi** — bitta loyihadagi bir nechta kalit foyda bermaydi.
- Bepul limitni chetlab o'tish uchun ko'p akkaunt/loyiha ochish Google APIs Terms of Service ga zid (limitlarni chetlab
  o'tishga urinish taqiqlangan) va akkauntlar bloklanishiga olib kelishi mumkin. Tavsiya: asosiy kalit — billing yoqilgan
  loyihadan; zaxira kalit — boshqa (ham pullik) loyihadan, faqat nosozlik uchun.

## 2. Eski Gemini kaliti oshkor bo'lgan (AUDIT K1)

- 2026-05-19 gacha kalit brauzer bundle'ida turgan. **O'sha davrda ishlatilgan kalitni Google AI Studio'da o'chirib, yangisini yarating.**
- Yangi tizimda kalit faqat backend'da turadi (`.env`), frontend'ga hech qachon chiqmaydi.

## 3. Shaxsiy ma'lumotlarni lokalizatsiya qilish (huquqshunos uchun)

- Mening tushunishimcha, O'zbekiston fuqarolarining shaxsiy ma'lumotlari O'zbekistondagi serverlarda saqlanishi talab qilinadi. **Buni huquqshunos tasdiqlashi kerak.**
- Bu PostgreSQL va rasmlar saqlanadigan joy (server/S3) tanloviga ta'sir qiladi. Gemini'ga yuborish (xorijga) ham alohida savol.

## 4. Ensiklopediya matnlari agronom tekshiruvidan o'tmagan

- 55 ekin va 199 kasallik/zararkunanda bo'yicha boshlang'ich matnlar (belgilar, sabablar, mavsum, agrotexnik choralar) dasturchi (AI) tomonidan umumiy agronomik bilimlar asosida yozilgan va **`draft`** holatida turadi. Ular Toshkent viloyati sharoitiga, nomlar esa mahalliy atamalarga mos kelishini agronom tekshirishi shart; ayrim ekinlar (masalan, pista, bodom, choy) pilot hududi uchun dolzarb bo'lmasligi mumkin.
- Gemini uchun yopiq ro'yxat 254 yorliqqa yetdi: `GEMINI_ENUM_MAX` dan oshganda javob sxemasi enum'siz ishlaydi, ro'yxatdan tashqari javoblarni server rad etadi. Ko'p o'xshash yorliqlar (masalan, ko'p ekindagi 'shira') aniqlikni pasaytirishi mumkin — foydalanuvchidan ekinni tanlash so'raladi.
- Farmerga faqat agronom `published` qilgan maqola va `approved` qilgan tavsiya ko'rinadi.
- **`SEED_DEMO=true` hamma narsani tekshiruvsiz nashr qiladi va `DEMO-` mahsulot/dorixonalarni qo'shadi — faqat lokal sinov uchun. Prod'da `ENV=prod` bo'lsa demo seed ishlamaydi.**
- Kimyoviy vosita va dozalar umuman kiritilmagan: ularni agronom davlat ro'yxati va yorliqdan kiritadi.

## 5. Model aniqligi

- model v0.1 (2026-12-03): GPU'siz, muzlatilgan backbone bilan o'qitilgan bazaviy model. val dala qismida 90%
  accuracy — bu ochiq datasetlar (asosan Bangladesh, Pokiston, Hindiston, Efiopiya) bo'yicha va optimistik;
  Toshkent dalasida pastroq bo'lishi kutiladi. Model faqat 38 sinfni biladi (254 dan) — qolganlarida u "boshqa
  narsa"ni eng yaqin ma'lum sinf deb ko'rsatishi mumkin; shuning uchun gibrid rejim va 0.60 chegarasi muhim.
- Datasetlar: egasining `datasets.yaml` fayli kelmagan; manifestni Claude Code tuzdi (20 dataset, litsenziyalar manba
  API'laridan o'qilgan, snapshotlar `ml/data/raw/<id>/LICENSE_SNAPSHOT.*`). Egasi tier tasnifini ko'rib chiqishi kerak.
- Ochiq datasetlar sifati: GVLiD'da 1 068 ta bayt-bayt nusxa va bir xil suratlar ham "esca", ham "leaf blight"
  papkasida; PlantDoc'da bir xil rasm turli kasallik sifatida; CherryLeaf-KG'da 400 surat ikkinchi marta (kesilgan);
  ikkita baqlajon dataseti bayt-bayt bir xil. Pipeline ularni olib tashlaydi, lekin yorliqlarga to'liq ishonib
  bo'lmaydi — agronom tanlab tekshirishi kerak.
- Ko'p sinflar faqat laboratoriya rasmlaridan (PlantVillage: olma, qalampir, pomidor mozaikasi va boshqalar) yoki
  umuman yo'q (bodring un-shudringi, g'o'za zararkunandalari, olcha...). Bo'shliqlar ro'yxati `ml/docs/DATASETS.md`
  5-bo'limida — Toshkent dala rasmlari bilan to'ldiriladi.

- Laboratoriya datasetlaridagi (PlantVillage) yuqori aniqlik dala rasmlariga o'tmaydi. Yakuniy raqam faqat `field_test` (≥300 dala rasmi) bo'yicha `docs/MODEL_EVAL.md` da e'lon qilinadi. Oldindan raqam va'da qilinmaydi.
- Ishonch kalibrlanmagan modelda 0.60 chegarasi ma'nosiz — `calibrate.py` majburiy qadam.

## 6. AI Agronom chat cheklanmagan (egasi qarori, 2026-12-01)

- Chat erkin javob beradi va dori/doza haqida ham gapirishi mumkin — bu TZ 10-bo'limidagi tashxis qoidalariga kirmaydi.
- **Qilingan:** chat sahifasida va footerda ogohlantirish matni bor ("Dorini ishlatishdan oldin yorliqni o'qing va agronomga murojaat qiling").
- **Kerak:** huquqshunos mas'uliyatni cheklovchi matnni ko'rib chiqsin (TZ 8).

## 7. Email orqali kirish (egasi qarori, 2026-12-01 — TZ M1 dagi SMS o'rniga)

- **Emaili yo'q fermerlar** ro'yxatdan o'ta olmaydi. Pilotda fermerlar bilan tekshiring; kerak bo'lsa, agronom/hamkor
  yordamida email ochib berish yoki Telegram bot (u ham email kod orqali bog'lanadi) yo'li.
- **Xat spamga tushishi:** prod'da o'z domeningizdan, SPF va DKIM sozlangan SMTP orqali yuboring. Gmail SMTP (app password)
  pilot uchun yetadi, lekin kunlik yuborish limiti bor — ko'p foydalanuvchida tranzaksion servisga o'ting.
- Kod 10 daqiqa amal qiladi, 5 marta noto'g'ri kiritilsa bekor bo'ladi; manzilga 1 ta/daqiqa va bitta IP'dan soatiga 20 ta
  so'rov. Xat yuborilmasa, kod darhol bekor qilinadi.
- Telefon raqam endi tasdiqlanmagan kontakt maydoni (yetkazib berish uchun), login emas va unique emas.

## 8. Agrodorixona (MVP-2) — huquqiy

- Platforma sotuvchimi yoki vositachimi, qanday ruxsatnomalar kerak, kimyoviy vositalarni tashish qoidalari — TZ 8 bo'yicha huquqshunosga savollar. Kerakli hujjatlar ro'yxati sozlanadi (`Admin → required-docs`).
- Pilotda faqat naqd to'lov (COD). Click/Payme keyingi bosqich.
- Komissiya foizi `COMMISSION_RATE` (hozir 0) — egasi pilotdan keyin belgilaydi.

## 9. Infratuzilma

- Bitta server, `docker compose`. PostgreSQL va `storage` hajmi uchun **zaxira nusxa (backup) sozlanmagan** — prod'dan oldin kerak.
- HTTPS yo'q (lokal). Prod'da reverse proxy + TLS kerak.
- JWT brauzerda localStorage'da saqlanadi; XSS xavfi CSP sarlavhasi bilan kamaytirilgan. Keyinchalik httpOnly cookie'ga o'tish mumkin.

## 10. Boshqa

- Tuman markazlarining koordinatalari taxminiy (faqat xarita va masofa uchun). Tumanlar ro'yxatini rasmiy ro'yxat bilan solishtiring.
- Kontaktlar (`CONTACT_*`) va to'lov havolasi (`PAYMENT_URL`) bo'sh — saytda ko'rinmaydi. Egasi to'ldiradi.
- Landing sahifasidagi bitta Unsplash rasmi tashqi havola orqali yuklanadi — litsenziyasini tekshiring yoki o'z rasmingiz bilan almashtiring.
- `npm audit`: 2 ta o'rta darajali zaiflik qoldi (`@tailwindcss/typography` → `postcss-selector-parser`, faqat build vaqtida ishlaydi).

## 11. Super admin paneli

- Super admin hamma narsaga ruxsatga ega: hisobni faqat egasining shaxsiy emailiga bering, 2 bosqichli himoyani pochta hisobida yoqing (kirish pochtadagi kod orqali).
- CSV eksportda shaxsiy ma'lumotlar (email, telefon) bor; har eksport audit jurnaliga yoziladi.
- Panel sozlamalari `.env` qiymatini bekor qiladi; 'Standartga qaytarish' `.env` ga qaytaradi. Maxfiy kalitlar panelda yo'q.
