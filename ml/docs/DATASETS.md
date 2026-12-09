# Datasetlar hisoboti

_Avtomatik yaratiladi: `ml/scripts/*.py` (2026-12-03T11:48:56+00:00). Qo'lda tahrirlamang — `datasets.yaml`, `taxonomy.csv` va `docs/LICENSE_REVIEW.md` ni o'zgartiring._

Qoidalar: `train_pool` ga faqat **tier A** (commercial_use=yes) va `LICENSE_REVIEW.md` da tasdiqlangan **tier B** kiradi; **tier C hech qachon**. Laboratoriya rasmlari faqat pretrain uchun. `field_test` hech qachon o'qitishga kirmaydi. Augmentatsiyalangan papkalar olinmaydi.

## 1. Datasetlar holati

| id | tier | litsenziya | tijorat | turi | holat | rasm (manifest / haqiqiy) | sinflar | buzilgan | <224px | takror | augment. o'tkazildi |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `plantvillage` | A | CC0-1.0 | yes | mendeley/auto · lab | yuklandi | 55448 / 55448 | 39 | 0 | 1143 | 111 | 0 |
| `cherryleaf-kg` | A | CC-BY-4.0 | yes | mendeley/auto | yuklandi | 400 / 400 | 4 | 0 | 0 | 0 | 0 |
| `grape-gvlid` | A | CC-BY-4.0 | yes | mendeley/auto | yuklandi | 3477 / 3477 | 4 | 0 | 0 | 1248 | 0 |
| `grape-dil` | A | CC-BY-4.0 | yes | mendeley/auto | yuklandi | 3000 / 3001 | 5 | 0 | 0 | 427 | 18006 |
| `tomato-pakistan` | A | CC-BY-4.0 | yes | mendeley/auto | yuklandi | 830 / 830 | 6 | 0 | 33 | 46 | 7200 |
| `tomato-dil` | A | CC-BY-4.0 | yes | mendeley/auto | yuklandi | 2627 / 2627 | 10 | 0 | 0 | 6 | 0 |
| `potato-uncontrolled` | A | CC-BY-4.0 | yes | mendeley/auto | yuklandi | 3076 / 3076 | 7 | 0 | 0 | 81 | 0 |
| `potato-holeta` | A | CC-BY-4.0 | yes | mendeley/auto | yuklandi | 426 / 430 | 2 | 0 | 0 | 1 | 0 |
| `cucumber-bd` | A | CC-BY-4.0 | yes | mendeley/auto | yuklandi | 1280 / 1289 | 8 | 0 | 0 | 10 | 0 |
| `wheat-ethiopia` | A | CC-BY-4.0 | yes | mendeley/auto | yuklandi | 407 / 407 | 3 | 0 | 0 | 2 | 0 |
| `wheat-iari-rust` | A | CC-BY-4.0 | yes | mendeley/auto · lab | yuklandi | 859 / 859 | 2 | 0 | 0 | 4 | 0 |
| `cotton-sarcld` | A | CC-BY-4.0 | yes | mendeley/auto | yuklandi | 2137 / 2137 | 7 | 0 | 0 | 5 | 0 |
| `cotton-5class` | A | CC-BY-4.0 | yes | mendeley/auto | yuklandi | 1373 / 1373 | 5 | 0 | 0 | 249 | 0 |
| `cotton-severity` | A | CC-BY-4.0 | yes | mendeley/auto | yuklandi | ? / 980 | 4 | 0 | 6 | 2 | 0 |
| `eggplant-curated` | A | CC-BY-4.0 | yes | mendeley/auto | yuklandi | 1400 / 1400 | 7 | 0 | 0 | 26 | 0 |
| `plantdoc` | B | CC-BY-4.0 | yes | url/auto | yuklandi | 2598 / 2572 | 28 | 0 | 111 | 70 | 0 |
| `plant-pathology-2020` | B | unknown | unknown | kaggle/auto | qo'lda yuklash kerak — Kaggle kaliti yo'q | 3651 / — | — | — | — | — | — |
| `plantwild` | C | CC-BY-NC-ND-4.0 | no | manual/manual | yuklanmaydi (tier C) | ? / — | — | — | — | — | — |
| `plantseg` | C | CC-BY-NC-ND-4.0 | no | manual/manual | yuklanmaydi (tier C) | ? / — | — | — | — | — | — |

## 2. Bloklangan domenlar va qo'lda yuklash

- Bloklangan domen yo'q.
- Tier C (`plantwild`, `plantseg`) yuklanmaydi — o'qitishda ishlatilmaydi.
- `plant-pathology-2020`: https://www.kaggle.com/competitions/plant-pathology-2020-fgvc7/rules → fayllarni `ml/data/raw/plant-pathology-2020/` ga qo'ying, keyin `python ml/scripts/verify_datasets.py --only plant-pathology-2020`.

## 3. Litsenziya holati

### Tier A — toza
- `plantvillage` (CC0-1.0, commercial_use=yes)
- `cherryleaf-kg` (CC-BY-4.0, commercial_use=yes)
- `grape-gvlid` (CC-BY-4.0, commercial_use=yes)
- `grape-dil` (CC-BY-4.0, commercial_use=yes)
- `tomato-pakistan` (CC-BY-4.0, commercial_use=yes)
- `tomato-dil` (CC-BY-4.0, commercial_use=yes)
- `potato-uncontrolled` (CC-BY-4.0, commercial_use=yes)
- `potato-holeta` (CC-BY-4.0, commercial_use=yes)
- `cucumber-bd` (CC-BY-4.0, commercial_use=yes)
- `wheat-ethiopia` (CC-BY-4.0, commercial_use=yes)
- `wheat-iari-rust` (CC-BY-4.0, commercial_use=yes)
- `cotton-sarcld` (CC-BY-4.0, commercial_use=yes)
- `cotton-5class` (CC-BY-4.0, commercial_use=yes)
- `cotton-severity` (CC-BY-4.0, commercial_use=yes)
- `eggplant-curated` (CC-BY-4.0, commercial_use=yes)

### Tier B — tasdiqlash kerak
- `plantdoc` (CC-BY-4.0, commercial_use=yes) — **savol:** LICENSE matni rasmlarning o'zini ham qamrab oladimi (rasmlar internetdan yig'ilgan)? Tijoriy model uchun mualliflikni ko'rsatish yetarlimi? Eslatma: bir xil rasmlar turli kasallik sifatida belgilangan holatlar bor.
- `plant-pathology-2020` (unknown, commercial_use=unknown) — **savol:** Kaggle musobaqa qoidalari ma'lumotni musobaqadan tashqari tijoriy maqsadda ishlatishga ruxsat beradimi?

### Tier C — chetlangan
- `plantwild` (CC-BY-NC-ND-4.0, commercial_use=no) — o'qitish/fine-tune uchun ishlatilmaydi (kod darajasida bloklangan).
- `plantseg` (CC-BY-NC-ND-4.0, commercial_use=no) — o'qitish/fine-tune uchun ishlatilmaydi (kod darajasida bloklangan).

## 4. train_pool: ekin × kasallik

Jami: **41998** rasm (train 35699 / val 6299); manbalar: cherryleaf-kg, cotton-5class, cotton-sarcld, cotton-severity, cucumber-bd, eggplant-curated, grape-dil, grape-gvlid, plantvillage, potato-holeta, potato-uncontrolled, tomato-dil, tomato-pakistan, wheat-ethiopia, wheat-iari-rust. Olib tashlandi: takror 1246, field_test'ga o'xshash 0, yorliq ziddiyati 814, kichik/buzilgan 0.

| ekin | kasallik | jami | train | val | pretrain (lab) | dala | holat |
|---|---|---|---|---|---|---|---|
| apple | apple-black-rot | 621 | 528 | 93 | 621 | 0 | ok |
| apple | apple-healthy | 1638 | 1392 | 246 | 1638 | 0 | ok |
| apple | apple-rust | 275 | 234 | 41 | 275 | 0 | ok |
| apple | apple-scab | 630 | 536 | 94 | 630 | 0 | ok |
| cherry | cherry-chlorosis | 100 | 85 | 15 | 0 | 100 | **rare** (<150) |
| cherry | cherry-healthy | 954 | 811 | 143 | 854 | 100 | ok |
| cherry | cherry-monilia | 100 | 85 | 15 | 0 | 100 | **rare** (<150) |
| cherry | cherry-shot-hole | 100 | 85 | 15 | 0 | 100 | **rare** (<150) |
| cotton | cotton-gummosis | 559 | 475 | 84 | 0 | 559 | ok |
| cotton | cotton-healthy | 1220 | 1037 | 183 | 0 | 1220 | ok |
| cotton | cotton-verticillium-wilt | 283 | 241 | 42 | 0 | 283 | ok |
| cucumber | cucumber-downy-mildew | 160 | 136 | 24 | 0 | 160 | ok |
| cucumber | cucumber-healthy | 160 | 136 | 24 | 0 | 160 | ok |
| eggplant | eggplant-healthy | 200 | 170 | 30 | 0 | 200 | ok |
| grape | grape-black-rot | 1742 | 1481 | 261 | 1180 | 562 | ok |
| grape | grape-downy-mildew | 312 | 265 | 47 | 0 | 312 | ok |
| grape | grape-esca | 2090 | 1777 | 313 | 1383 | 707 | ok |
| grape | grape-healthy | 2267 | 1927 | 340 | 423 | 1844 | ok |
| grape | grape-leaf-blight | 1228 | 1044 | 184 | 1076 | 152 | ok |
| pepper | pepper-bacterial-blight | 997 | 847 | 150 | 997 | 0 | ok |
| pepper | pepper-healthy | 1478 | 1256 | 222 | 1478 | 0 | ok |
| potato | potato-early-blight | 1000 | 850 | 150 | 1000 | 0 | ok |
| potato | potato-healthy | 714 | 607 | 107 | 152 | 562 | ok |
| potato | potato-late-blight | 1376 | 1170 | 206 | 1000 | 376 | ok |
| tomato | tomato-bacterial-spot | 2502 | 2127 | 375 | 2127 | 375 | ok |
| tomato | tomato-early-blight | 1311 | 1114 | 197 | 1000 | 311 | ok |
| tomato | tomato-healthy | 1820 | 1547 | 273 | 1585 | 235 | ok |
| tomato | tomato-late-blight | 2164 | 1840 | 324 | 1901 | 263 | ok |
| tomato | tomato-leaf-mold | 1203 | 1022 | 181 | 952 | 251 | ok |
| tomato | tomato-mosaic-virus | 373 | 317 | 56 | 373 | 0 | ok |
| tomato | tomato-septoria-leaf-spot | 1942 | 1650 | 292 | 1771 | 171 | ok |
| tomato | tomato-spider-mite | 1983 | 1686 | 297 | 1676 | 307 | ok |
| tomato | tomato-target-spot | 1404 | 1193 | 211 | 1404 | 0 | ok |
| tomato | tomato-yellow-leaf-curl-virus | 5831 | 4956 | 875 | 5357 | 474 | ok |
| wheat | wheat-healthy | 590 | 502 | 88 | 489 | 101 | ok |
| wheat | wheat-leaf-rust | 366 | 311 | 55 | 366 | 0 | ok |
| wheat | wheat-septoria | 97 | 82 | 15 | 0 | 97 | **rare** (<150) |
| wheat | wheat-yellow-rust | 208 | 177 | 31 | 0 | 208 | ok |

Bir xil (yoki deyarli bir xil) surat turli yorliq bilan — olib tashlandi, agronom ko'rib chiqsin:

- grape-gvlid:grape-esca <> grape-gvlid:grape-leaf-blight: 364 rasm
- grape-dil:grape-black-rot <> grape-dil:grape-healthy: 78 rasm
- grape-dil:grape-downy-mildew <> grape-dil:grape-healthy: 75 rasm
- grape-dil:grape-black-rot <> grape-dil:grape-downy-mildew: 69 rasm
- grape-gvlid:grape-black-rot <> grape-gvlid:grape-esca: 18 rasm
- grape-gvlid:grape-black-rot <> grape-gvlid:grape-leaf-blight: 16 rasm
- cotton-5class:cotton-gummosis <> cotton-5class:cotton-verticillium-wilt: 10 rasm
- tomato-pakistan:tomato-early-blight <> tomato-pakistan:tomato-septoria-leaf-spot: 6 rasm
- tomato-pakistan:tomato-early-blight <> tomato-pakistan:tomato-late-blight: 6 rasm
- tomato-pakistan:tomato-early-blight <> tomato-pakistan:tomato-leaf-mold: 2 rasm
- grape-gvlid:grape-esca <> grape-gvlid:grape-healthy: 1 rasm

Kam sinflar (rare, <150): `cherry/cherry-chlorosis`, `cherry/cherry-monilia`, `cherry/cherry-shot-hole`, `wheat/wheat-septoria`

## 5. Bo'shliqlar (ochiq ma'lumot yetmaydi → Toshkent dala rasmlari bilan to'ldiriladi)

- **tomato** — rasm yo'q: `tomato-gray-mold`, `tomato-whitefly`; faqat laboratoriya rasmi: `tomato-mosaic-virus`, `tomato-target-spot`
- **cucumber** — rasm yo'q: `cucumber-aphids`, `cucumber-bacterial-blight`, `cucumber-powdery-mildew`, `cucumber-whitefly`
- **potato** — rasm yo'q: `potato-colorado-beetle`, `potato-common-scab`, `potato-virus-y`; faqat laboratoriya rasmi: `potato-early-blight`
- **apple** — rasm yo'q: `apple-codling-moth`, `apple-fire-blight`, `apple-powdery-mildew`; faqat laboratoriya rasmi: `apple-black-rot`, `apple-healthy`, `apple-rust`, `apple-scab`
- **grape** — rasm yo'q: `grape-berry-moth`, `grape-gray-mold`, `grape-powdery-mildew`, `grape-spider-mite`
- **cherry** — rasm yo'q: `cherry-cherry-fly`, `cherry-coccomycosis`
- **sourcherry** — rasm yo'q: `sourcherry-aphids`, `sourcherry-coccomycosis`, `sourcherry-healthy`, `sourcherry-monilia`
- **wheat** — rasm yo'q: `wheat-aphids`, `wheat-powdery-mildew`, `wheat-smut`, `wheat-sunn-pest`; faqat laboratoriya rasmi: `wheat-leaf-rust`
- **cotton** — rasm yo'q: `cotton-aphids`, `cotton-black-root-rot`, `cotton-bollworm`, `cotton-spider-mite`, `cotton-whitefly`
- **pepper** — rasm yo'q: `pepper-aphids`, `pepper-phytophthora`, `pepper-verticillium-wilt`; faqat laboratoriya rasmi: `pepper-bacterial-blight`, `pepper-healthy`
- **eggplant** — rasm yo'q: `eggplant-colorado-beetle`, `eggplant-spider-mite`, `eggplant-verticillium-wilt`, `eggplant-whitefly`

## 6. taxonomy.csv da yo'q sinflar

- yo'q (yoki verify hali ishga tushirilmagan)

## 7. field_test

- Rasmlar: 0 (maqsad ≥300). Papka: `ml/data/field_test/<disease_id>/`. O'qitishga kirmaydi; unga o'xshash rasmlar train_pool dan chiqarib tashlanadi.
