# field_test — Toshkent viloyati dala rasmlari

**Bu papkadagi rasmlar hech qachon o'qitishga kirmaydi** (KORGON_DATASETS_TZ, 3-qoida). Model aniqligi faqat
shu rasmlar bo'yicha e'lon qilinadi.

- Tuzilma: `field_test/<disease_id>/*.jpg`. `<disease_id>` — ensiklopediyadagi slug (masalan `tomato-late-blight`,
  `grape-healthy`).
- Belgilaydi: hamkor agronom. Maqsad: ekin × kasallik bo'yicha taqsimlangan kamida 300 rasm.
- `build_train_pool.py` shu rasmlarga o'xshash (deyarli bir xil) rasmlarni `train_pool` dan chiqarib tashlaydi.
- Rasmlar git'ga kiritilmaydi (`.gitignore`): fermerlarning shaxsiy fotolari bo'lishi mumkin.
