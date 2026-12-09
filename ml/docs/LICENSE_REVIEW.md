# Litsenziya tasdiqlash yozuvlari (Tier B)

`build_train_pool.py` shu jadvalni o'qiydi. **Tier B** dataset `train_pool` ga faqat shu yerda `qaror = approved`,
`kim` va `sana` to'ldirilgan qator bo'lsa kiradi. **Tier C** uchun yozuv hech narsani o'zgartirmaydi — u
o'qitishga hech qachon kirmaydi. `rejected` qatori tier A manbani ham to'xtatadi.

Qanday to'ldiriladi:
1. `python ml/scripts/fetch_datasets.py --license-only --only <id>` — litsenziya sahifasining snapshoti
   `ml/data/raw/<id>/LICENSE_SNAPSHOT.*` ga tushadi (isbot).
2. Egasi (yoki yurist) litsenziyani o'qiydi yoki mualliflardan ruxsat so'raydi.
3. Qaror shu jadvalga yoziladi: `asos` ustunida havola, snapshot nomi yoki xat sanasi.

| dataset_id | qaror | kim | sana | asos |
|---|---|---|---|---|
