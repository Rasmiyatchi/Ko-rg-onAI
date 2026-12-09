"""Evaluation report (TZ 5.4): overall, per-class, confusion matrix, and field_test — the only number
that counts as the model's real accuracy. Writes docs/MODEL_EVAL.md and <run>/eval.json.

    python ml/evaluate.py --run ml/runs/latest
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

import numpy as np
import torch
from calibrate import ece, softmax
from common import ROOT, read_csv, write_csv
from torch.utils.data import DataLoader
from train import CsvDataset, eval_tf, macro_f1, predict_logits


def metrics(probs: np.ndarray, y: np.ndarray, labels: list[dict], threshold: float) -> dict:
    if len(y) == 0:
        return {"images": 0}
    pred, conf = probs.argmax(1), probs.max(1)
    n = len(labels)
    per_class = []
    for c in range(n):
        tp = int(np.sum((pred == c) & (y == c)))
        fp = int(np.sum((pred == c) & (y != c)))
        fn = int(np.sum((pred != c) & (y == c)))
        support = int(np.sum(y == c))
        if support == 0 and tp + fp == 0:
            continue
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        per_class.append({"disease_id": labels[c]["disease_id"], "support": support, "precision": round(p, 3),
                          "recall": round(r, 3), "f1": round(2 * p * r / (p + r), 3) if p + r else 0.0})
    covered = conf >= threshold
    cm = np.zeros((n, n), dtype=int)
    for t, p_ in zip(y, pred, strict=True):
        cm[t, p_] += 1
    return {
        "images": int(len(y)),
        "accuracy": round(float((pred == y).mean()), 4),
        "macro_f1": round(macro_f1(y, pred, n), 4),
        "ece": round(ece(probs, y), 4),
        "coverage_at_threshold": round(float(covered.mean()), 4),
        "accuracy_when_confident": round(float((pred[covered] == y[covered]).mean()), 4) if covered.any() else None,
        "per_class": per_class,
        "confusion": cm.tolist(),
    }


def md_table(m: dict) -> str:
    if not m.get("images"):
        return "_ma'lumot yo'q_\n"
    lines = ["| Sinf | Rasm | Precision | Recall | F1 |", "|---|---|---|---|---|"]
    lines += [f"| {c['disease_id']} | {c['support']} | {c['precision']} | {c['recall']} | {c['f1']} |" for c in m["per_class"]]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, default=ROOT / "runs" / "latest")
    ap.add_argument("--splits", type=Path, default=ROOT / "data" / "splits")
    ap.add_argument("--threshold", type=float, default=0.60)
    ap.add_argument("--report", type=Path, default=ROOT.parent / "docs" / "MODEL_EVAL.md")
    ap.add_argument("--batch", type=int, default=64)
    args = ap.parse_args()

    import timm

    ckpt = torch.load(args.run / "best.pt", map_location="cpu")
    labels = ckpt["labels"]
    temperature = 1.0
    cal = args.run / "calibration.json"
    if cal.exists():
        temperature = json.loads(cal.read_text())["temperature"]
    else:
        print("WARNING: not calibrated — run calibrate.py first (TZ 5.4)")
    model = timm.create_model(ckpt["model"], pretrained=False, num_classes=len(labels))
    model.load_state_dict(ckpt["state_dict"])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    index = {lab["disease_id"]: i for i, lab in enumerate(labels)}

    results = {}
    val_path = args.splits / "val.csv"
    val_rows = read_csv(val_path) if val_path.exists() else []
    sources = {
        "test": lambda: read_csv(args.splits / "test.csv") if (args.splits / "test.csv").exists() else [],
        "field_test": lambda: read_csv(args.splits / "field_test.csv") if (args.splits / "field_test.csv").exists() else [],
        # interim numbers until field_test exists: val was used to pick the model -> optimistic
        "val_field": lambda: [r for r in val_rows if r.get("purpose", "finetune") == "finetune"],
        "val_lab": lambda: [r for r in val_rows if r.get("purpose") == "pretrain"],
    }
    for split, load in sources.items():
        rows = load()
        ds = CsvDataset(rows, index, eval_tf(ckpt["img"]), ckpt["img"])
        skipped = len(rows) - len(ds)
        if len(ds):
            logits, y = predict_logits(model, DataLoader(ds, batch_size=args.batch), device)
            results[split] = metrics(softmax(logits / temperature), y, labels, args.threshold)
        else:
            results[split] = {"images": 0}
        results[split]["skipped_unknown_class"] = skipped
    for split in ("test", "val_field"):
        write_csv(args.run / f"confusion_{split}.csv",
                  [dict(zip(["true"] + [lab["disease_id"] for lab in labels], [labels[i]["disease_id"], *row], strict=True))
                   for i, row in enumerate(results[split].get("confusion", []))],
                  ["true"] + [lab["disease_id"] for lab in labels])
    (args.run / "eval.json").write_text(json.dumps({"temperature": temperature, "threshold": args.threshold, **results}, indent=2))

    ft = results["field_test"]
    status = ("**Yakuniy ko'rsatkich (field_test)**" if ft.get("images", 0) >= 300
              else f"**field_test hali tayyor emas ({ft.get('images', 0)}/300 rasm) — yakuniy aniqlik e'lon qilinmaydi.**")
    t = results["test"]
    val_rows_md = "\n".join(
        f"| {name} | {r.get('images', 0)} | {r.get('accuracy', '—')} | {r.get('macro_f1', '—')} | {r.get('ece', '—')} | "
        f"{r.get('coverage_at_threshold', '—')} | {r.get('accuracy_when_confident', '—')} |"
        for name, r in (("dala (finetune)", results["val_field"]), ("laboratoriya (pretrain)", results["val_lab"])))
    report = f"""# Model baholash hisoboti

Sana: {date.today().isoformat()} · Arxitektura: `{ckpt['model']}` · Sinflar: {len(labels)} · Temperature: {temperature}
Ishonch chegarasi: {args.threshold}

{status}

> Laboratoriya rasmlaridagi (test) aniqlik real dala sharoitiga o'tmaydi. Qaror faqat field_test bo'yicha qabul qilinadi (TZ 5.2).

## field_test (Toshkent viloyati, agronom belgilagan)

| Rasm | Accuracy | Macro-F1 | ECE | Chegaradan yuqori ulush | Shu ulushdagi aniqlik |
|---|---|---|---|---|---|
| {ft.get('images', 0)} | {ft.get('accuracy', '—')} | {ft.get('macro_f1', '—')} | {ft.get('ece', '—')} | {ft.get('coverage_at_threshold', '—')} | {ft.get('accuracy_when_confident', '—')} |

{md_table(ft)}
## test (datasetlardan ajratilgan qism)

| Rasm | Accuracy | Macro-F1 | ECE | Chegaradan yuqori ulush | Shu ulushdagi aniqlik |
|---|---|---|---|---|---|
| {t.get('images', 0)} | {t.get('accuracy', '—')} | {t.get('macro_f1', '—')} | {t.get('ece', '—')} | {t.get('coverage_at_threshold', '—')} | {t.get('accuracy_when_confident', '—')} |

{md_table(t)}
## val — oraliq ko'rsatkich (model tanlashda ishlatilgan, shuning uchun optimistik)

field_test tayyor bo'lguncha yo'nalish uchun. Dala qismi — ochiq datasetlarning dala rasmlari (Toshkent emas).

| Qism | Rasm | Accuracy | Macro-F1 | ECE | Chegaradan yuqori ulush | Shu ulushdagi aniqlik |
|---|---|---|---|---|---|---|
{val_rows_md}

### val — dala qismi, sinflar bo'yicha

{md_table(results["val_field"])}
Confusion matrix: `{(args.run / 'confusion_val_field.csv').as_posix()}`
"""
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(report, encoding="utf-8")
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ("per_class", "confusion")} for k, v in results.items()}, indent=2))
    print(f"report -> {args.report}")


if __name__ == "__main__":
    main()
