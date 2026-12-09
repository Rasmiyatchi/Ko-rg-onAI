"""Temperature scaling on the validation split (TZ 5.4: calibration is mandatory — the 0.60 threshold
only makes sense for calibrated confidence).

    python ml/calibrate.py --run ml/runs/latest
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch
from common import ROOT, read_csv
from torch.utils.data import DataLoader
from train import CsvDataset, eval_tf, predict_logits


def ece(probs: np.ndarray, y: np.ndarray, bins: int = 15) -> float:
    conf, pred = probs.max(1), probs.argmax(1)
    edges = np.linspace(0, 1, bins + 1)
    total = 0.0
    for lo, hi in zip(edges[:-1], edges[1:], strict=True):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            total += m.mean() * abs((pred[m] == y[m]).mean() - conf[m].mean())
    return float(total)


def softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - x.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


def fit_temperature(logits: np.ndarray, y: np.ndarray) -> float:
    lt, yt = torch.tensor(logits, dtype=torch.float32), torch.tensor(y)
    log_t = torch.zeros(1, requires_grad=True)
    opt = torch.optim.LBFGS([log_t], lr=0.05, max_iter=200)
    nll = torch.nn.CrossEntropyLoss()

    def closure():
        opt.zero_grad()
        loss = nll(lt / log_t.exp(), yt)
        loss.backward()
        return loss

    opt.step(closure)
    return float(log_t.exp().item())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, default=ROOT / "runs" / "latest")
    ap.add_argument("--splits", type=Path, default=ROOT / "data" / "splits")
    ap.add_argument("--batch", type=int, default=64)
    args = ap.parse_args()

    import timm

    ckpt = torch.load(args.run / "best.pt", map_location="cpu")
    labels = ckpt["labels"]
    model = timm.create_model(ckpt["model"], pretrained=False, num_classes=len(labels))
    model.load_state_dict(ckpt["state_dict"])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    index = {lab["disease_id"]: i for i, lab in enumerate(labels)}
    ds = CsvDataset(read_csv(args.splits / "val.csv"), index, eval_tf(ckpt["img"]), ckpt["img"])
    logits, y = predict_logits(model, DataLoader(ds, batch_size=args.batch), device)
    t = fit_temperature(logits, y)
    before, after = ece(softmax(logits), y), ece(softmax(logits / t), y)
    out = {"temperature": round(t, 4), "ece_before": round(before, 4), "ece_after": round(after, 4), "val_images": len(y)}
    (args.run / "calibration.json").write_text(json.dumps(out, indent=2))
    print(out)


if __name__ == "__main__":
    main()
