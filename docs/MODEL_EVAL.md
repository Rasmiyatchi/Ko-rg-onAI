# Model baholash hisoboti

Sana: 2026-12-03 · Arxitektura: `efficientnet_b0` · Sinflar: 38 · Temperature: 0.4647
Ishonch chegarasi: 0.6

**field_test hali tayyor emas (0/300 rasm) — yakuniy aniqlik e'lon qilinmaydi.**

> Laboratoriya rasmlaridagi (test) aniqlik real dala sharoitiga o'tmaydi. Qaror faqat field_test bo'yicha qabul qilinadi (TZ 5.2).

## field_test (Toshkent viloyati, agronom belgilagan)

| Rasm | Accuracy | Macro-F1 | ECE | Chegaradan yuqori ulush | Shu ulushdagi aniqlik |
|---|---|---|---|---|---|
| 0 | — | — | — | — | — |

_ma'lumot yo'q_

## test (datasetlardan ajratilgan qism)

| Rasm | Accuracy | Macro-F1 | ECE | Chegaradan yuqori ulush | Shu ulushdagi aniqlik |
|---|---|---|---|---|---|
| 0 | — | — | — | — | — |

_ma'lumot yo'q_

## val — oraliq ko'rsatkich (model tanlashda ishlatilgan, shuning uchun optimistik)

field_test tayyor bo'lguncha yo'nalish uchun. Dala qismi — ochiq datasetlarning dala rasmlari (Toshkent emas).

| Qism | Rasm | Accuracy | Macro-F1 | ECE | Chegaradan yuqori ulush | Shu ulushdagi aniqlik |
|---|---|---|---|---|---|---|
| dala (finetune) | 1543 | 0.9021 | 0.8952 | 0.0361 | 0.9397 | 0.9303 |
| laboratoriya (pretrain) | 4756 | 0.9758 | 0.8465 | 0.013 | 0.9769 | 0.9862 |

### val — dala qismi, sinflar bo'yicha

| Sinf | Rasm | Precision | Recall | F1 |
|---|---|---|---|---|
| cherry-chlorosis | 15 | 1.0 | 1.0 | 1.0 |
| cherry-healthy | 15 | 0.923 | 0.8 | 0.857 |
| cherry-monilia | 15 | 0.933 | 0.933 | 0.933 |
| cherry-shot-hole | 15 | 0.778 | 0.933 | 0.848 |
| cotton-gummosis | 84 | 0.987 | 0.917 | 0.951 |
| cotton-healthy | 183 | 0.962 | 0.978 | 0.97 |
| cotton-verticillium-wilt | 42 | 0.933 | 1.0 | 0.966 |
| cucumber-downy-mildew | 24 | 0.852 | 0.958 | 0.902 |
| cucumber-healthy | 24 | 0.92 | 0.958 | 0.939 |
| eggplant-healthy | 30 | 0.938 | 1.0 | 0.968 |
| grape-black-rot | 84 | 0.641 | 0.488 | 0.554 |
| grape-downy-mildew | 47 | 0.43 | 0.723 | 0.54 |
| grape-esca | 106 | 0.981 | 0.962 | 0.971 |
| grape-healthy | 277 | 0.944 | 0.917 | 0.93 |
| grape-leaf-blight | 23 | 0.882 | 0.652 | 0.75 |
| potato-healthy | 84 | 0.988 | 0.952 | 0.97 |
| potato-late-blight | 56 | 0.881 | 0.929 | 0.904 |
| tomato-bacterial-spot | 56 | 1.0 | 1.0 | 1.0 |
| tomato-early-blight | 47 | 0.808 | 0.894 | 0.848 |
| tomato-healthy | 35 | 0.912 | 0.886 | 0.899 |
| tomato-late-blight | 39 | 0.842 | 0.821 | 0.831 |
| tomato-leaf-mold | 38 | 0.895 | 0.895 | 0.895 |
| tomato-septoria-leaf-spot | 26 | 0.773 | 0.654 | 0.708 |
| tomato-spider-mite | 46 | 0.979 | 1.0 | 0.989 |
| tomato-yellow-leaf-curl-virus | 71 | 0.985 | 0.93 | 0.957 |
| wheat-healthy | 15 | 1.0 | 1.0 | 1.0 |
| wheat-septoria | 15 | 1.0 | 1.0 | 1.0 |
| wheat-yellow-rust | 31 | 0.969 | 1.0 | 0.984 |

Confusion matrix: `C:/Users/User/Desktop/Projectst/ko'rg'in ai/ml/runs/latest/confusion_val_field.csv`
