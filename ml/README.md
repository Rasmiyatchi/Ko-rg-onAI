# O'z modelimizni o'qitish (TZ 5)

O'qitish GPU talab qiladi (Colab / Kaggle / ijaraga olingan GPU). Prod'da model ONNX ko'rinishida **CPU** da ishlaydi.

## 0. Muhit

```bash
python -m venv .venv && .venv/bin/pip install -r ml/requirements.txt     # GPU mashinada
# faqat CPU (tekshiruv uchun): pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

## 1. Ma'lumot (KORGON_DATASETS_TZ)

```
ml/
  datasets.yaml            # manifest: havola, tier A/B/C, litsenziya, md5, yuklash usuli
  taxonomy.csv             # dataset sinfi -> crop_id + disease_id, is_healthy, keep (agronom ko'rib chiqadi)
  docs/DATASETS.md         # avtomatik hisobot (holat, litsenziya, ekin × kasallik, bo'shliqlar)
  docs/LICENSE_REVIEW.md   # tier B tasdiqlash yozuvlari (kim, qachon, nimaga asoslanib)
  data/raw/<id>/           # yuklangan xom ma'lumot + SOURCE.json + LICENSE_SNAPSHOT.*      (git'da yo'q)
  data/interim/<id>/       # tozalangan JPEG                                                  (git'da yo'q)
  data/train_pool/         # <crop>/<disease>/*.jpg + manifest.csv                             (git'da yo'q)
  data/field_test/         # Toshkent dala rasmlari — HECH QACHON o'qitishga kirmaydi          (git'da yo'q)
```

```bash
python ml/scripts/fetch_datasets.py --list                 # manifest
python ml/scripts/fetch_datasets.py --license-only         # avval litsenziya sahifalarining snapshoti
python ml/scripts/fetch_datasets.py --tier A [--resume]    # yuklash (md5 tekshiriladi); manual -> ko'rsatma
python ml/scripts/verify_datasets.py                       # soni, sinflar, buzilgan, <224px, takror
python ml/scripts/build_train_pool.py                      # darvoza -> taxonomy -> dedup -> train/val
```

Qoidalar kod darajasida:
- **Litsenziya darvozasi:** `train_pool` ga faqat tier A (`commercial_use: yes`) va `LICENSE_REVIEW.md` da
  tasdiqlangan tier B kiradi. Tier C yoki ruxsatsiz manba tanlansa, `build_train_pool.py` **xato bilan to'xtaydi**
  (exit 3).
- **Laboratoriya rasmlari** (`domain: lab`, PlantVillage) faqat pretrain: `manifest.csv` da `purpose=pretrain`,
  `train.py --purpose finetune` ularni chiqarib tashlaydi.
- **field_test** o'qitishga kirmaydi; unga o'xshash rasmlar pool'dan olib tashlanadi, yo'llar kesishmasligi testda.
- **Augmentatsiyalangan papkalar** (nomida `augment`) olinmaydi; takrorlar manbalar ichida va orasida o'chiriladi.
- Bo'linish guruh bo'yicha (bitta barg/surat turli bo'linishga tushmaydi); <150 rasmli sinflar `rare`.
- `taxonomy.csv` dagi `keep=1` id lar ensiklopediyada bo'lishi shart (aks holda exit 4).
- Takror rasm: dHash nomzodi 64 px rangli nusxa bilan tasdiqlanadi; turli yorliqli takrorlar faqat o'zi tashlanadi
  (hisobotda agronom uchun ko'rsatiladi).
- Katta fayllar 8 ta parallel qismda yuklanadi (`SEGMENTS`), har qism uzilgan joydan davom etadi.
- Faqat tier A dan yig'ish: `python ml/scripts/build_train_pool.py --tier A` (tier B tasdiqlanmaguncha shunday).
- Testlar: `pytest ml/tests` (CI'da ham).

## 2. O'qitish pipeline

```bash
python ml/scripts/build_train_pool.py       # -> ml/data/train_pool + ml/data/splits/{train,val,field_test}.csv
python ml/train.py --model efficientnet_b0  # [--purpose pretrain|finetune] -> ml/runs/latest/best.pt
python ml/calibrate.py                      # temperature scaling (majburiy) -> calibration.json
python ml/evaluate.py                       # field_test -> docs/MODEL_EVAL.md
python ml/export_onnx.py --version 0.1      # -> ml/models/model_v0.1.onnx + .json (karta) + .md
```
(`python ml/prepare.py` eski buyruq — endi `build_train_pool.py` ni chaqiradi.)

## 3. Backend'ga ulash

`.env`:
```
LOCAL_MODEL_PATH=/models/model_v0.1.onnx
DIAGNOSIS_ENGINE=hybrid
```
`docker compose up -d backend worker` — `ml/models` papkasi konteynerga `/models` sifatida ulangan.
Har bir tashxisda `engine_version` saqlanadi, agronom panelida ikki dvigatel natijasini solishtirish mumkin.

## Qoidalar (TZ 5.2)

- Yakuniy aniqlik **faqat field_test** bo'yicha e'lon qilinadi; laboratoriya aniqligi (PlantVillage) hisobga olinmaydi.
- Bo'linish bitta barg/manba bo'yicha (bir xil bargning nusxalari turli to'plamga tushmaydi), takrorlar olib tashlanadi.
- Kalibrlanmagan modelni prod'ga qo'ymang: 0.60 chegarasi faqat kalibrlangan ishonchda ma'noga ega.
- Qayta o'qitish: agronom tasdiqlagan va foydalanuvchi `training_use` roziligini bergan rasmlar har chorakda qo'shiladi.

## GPU'siz o'qitish (CPU, noutbuk)

```bash
python ml/train_head.py --model efficientnet_b0 --views 2   # muzlatilgan backbone + klassifikator boshi
python ml/calibrate.py && python ml/evaluate.py && python ml/export_onnx.py --version 0.1
python ml/scripts/train_status.py --watch                   # qaysi bosqichda, necha foiz, qachon tugaydi
```

ImageNet backbone faqat bir marta (har rasm × ko'rinish) ishga tushadi, xususiyatlar bo'laklab keshlanadi (uzilsa
davom etadi), klassifikator daqiqalarda o'qiydi. `best.pt` formati `train.py` bilan bir xil. To'liq fine-tune —
GPU'da `train.py` bilan.

## model v0.1 (2026-12-03)

- `efficientnet_b0` (ImageNet), muzlatilgan backbone + chiziqli bosh; 38 sinf; train_pool 35 699 rasm × 2 ko'rinish.
- Ryzen 5 7520U CPU: xususiyatlar ~70 daqiqa (≈20 rasm/s), bosh 60 epoxa ~1 daqiqa.
- Eng yaxshi epoxa 21 (dala val macro-F1 bo'yicha tanlangan). Kalibrovka: temperature 0.4647, ECE 0.212 → 0.007.
- val (optimistik, tanlashda ishlatilgan): dala qismi accuracy 0.902, macro-F1 0.895; laboratoriya qismi 0.976.
  Zaif sinflar: uzum qora chirishi va soxta un-shudringi (F1 ~0.55). Batafsil: `docs/MODEL_EVAL.md`.
- ONNX: `ml/models/model_v0.1.onnx` (16 MB, PyTorch bilan farq 3e-6) + `model_v0.1.json` (karta). Backend:
  `LOCAL_MODEL_PATH=/models/model_v0.1.onnx`, `DIAGNOSIS_ENGINE=hybrid`.
- **Yakuniy aniqlik e'lon qilinmagan** — `field_test` (Toshkent, ≥300 rasm) hali bo'sh.
- Model fayllari git'da saqlanmaydi (`.gitignore`): `ml/models/` ni alohida zaxiralang.
