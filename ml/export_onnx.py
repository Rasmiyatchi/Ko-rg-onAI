"""Export the trained model to ONNX (CPU inference in production) + model card.

    python ml/export_onnx.py --run ml/runs/latest --version 0.1
    -> ml/models/model_v0.1.onnx, model_v0.1.json (read by backend LocalEngine), model_v0.1.md (human card)
Then set LOCAL_MODEL_PATH=/models/model_v0.1.onnx and DIAGNOSIS_ENGINE=hybrid in .env.
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import torch
from common import MEAN, ROOT, STD, read_csv


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, default=ROOT / "runs" / "latest")
    ap.add_argument("--version", required=True)
    ap.add_argument("--out", type=Path, default=ROOT / "models")
    ap.add_argument("--splits", type=Path, default=ROOT / "data" / "splits")
    args = ap.parse_args()

    import onnxruntime as ort
    import timm

    ckpt = torch.load(args.run / "best.pt", map_location="cpu")
    labels, size = ckpt["labels"], ckpt["img"]
    model = timm.create_model(ckpt["model"], pretrained=False, num_classes=len(labels))
    model.load_state_dict(ckpt["state_dict"])
    model.eval()

    args.out.mkdir(parents=True, exist_ok=True)
    onnx_path = args.out / f"model_v{args.version}.onnx"
    dummy = torch.randn(2, 3, size, size)
    torch.onnx.export(model, dummy, str(onnx_path), input_names=["input"], output_names=["logits"],
                      dynamic_axes={"input": {0: "batch"}, "logits": {0: "batch"}}, opset_version=17, dynamo=False)

    sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    with torch.no_grad():
        ref = model(dummy).numpy()
    got = sess.run(None, {"input": dummy.numpy()})[0]
    diff = float(np.abs(ref - got).max())
    if diff > 1e-3:
        raise SystemExit(f"ONNX output differs from PyTorch: max abs diff {diff}")

    cal = args.run / "calibration.json"
    temperature = json.loads(cal.read_text())["temperature"] if cal.exists() else 1.0
    if not cal.exists():
        print("WARNING: exporting an UNCALIBRATED model (TZ 5.4 requires calibration)")
    ev = json.loads((args.run / "eval.json").read_text()) if (args.run / "eval.json").exists() else {}
    datasets = sorted({r["dataset"] for r in read_csv(args.splits / "train.csv")}) if (args.splits / "train.csv").exists() else []
    card = {
        "version": args.version,
        "arch": ckpt["model"],
        "input_size": size,
        "mean": MEAN,
        "std": STD,
        "temperature": temperature,
        "labels": labels,
        "trained_on": datasets,
        "metrics": {k: {kk: v.get(kk) for kk in ("images", "accuracy", "macro_f1", "ece")} for k, v in ev.items()
                    if isinstance(v, dict)},
        "created_at": datetime.now(UTC).isoformat(),
        "onnx_max_abs_diff": diff,
    }
    onnx_path.with_suffix(".json").write_text(json.dumps(card, indent=2), encoding="utf-8")
    attribution = "\n".join(f"- {d}" for d in datasets) or "- (noma'lum)"
    onnx_path.with_suffix(".md").write_text(f"""# Model kartasi v{args.version}

- Arxitektura: {ckpt['model']}, kirish {size}×{size}, sinflar: {len(labels)}
- Kalibrovka temperature: {temperature}
- O'qitishda ishlatilgan datasetlar (CC BY datasetlar uchun mualliflik — ml/docs/DATASETS.md):
{attribution}
- Baholash: docs/MODEL_EVAL.md (yakuniy aniqlik faqat field_test bo'yicha)
- Cheklovlar: ro'yxatdagi sinflardan tashqaridagi kasalliklarni tanimaydi; dori yoki doza tavsiya qilmaydi.
""", encoding="utf-8")
    print(f"exported {onnx_path} (max diff {diff:.2e}), card -> {onnx_path.with_suffix('.json')}")


if __name__ == "__main__":
    main()
