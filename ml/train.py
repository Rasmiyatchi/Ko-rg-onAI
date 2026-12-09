"""Transfer learning (pretrained CNN/ViT via timm) on the prepared splits.

    python ml/train.py --model efficientnet_b0 --epochs 20            # GPU (Colab/Kaggle) recommended
    python ml/train.py --model mobilenetv3_small_100 --epochs 1 --no-pretrained --limit 64   # CPU smoke test
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from common import MEAN, ROOT, STD, RandomJpeg, eval_resize_crop, load_labels, read_csv, seed_everything
from PIL import Image
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms as T


class CsvDataset(Dataset):
    def __init__(self, rows: list[dict], label_index: dict[str, int], tf, size: int):
        self.rows = [r for r in rows if r["disease_id"] in label_index]
        self.label_index, self.tf, self.size = label_index, tf, size

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, i: int):
        r = self.rows[i]
        img = Image.open(r["path"]).convert("RGB")
        return self.tf(img), self.label_index[r["disease_id"]]


def train_tf(size: int):
    # field conditions: light, rotation, framing, blur, phone JPEG compression, partial occlusion
    return T.Compose([
        T.RandomResizedCrop(size, scale=(0.5, 1.0)),
        T.RandomHorizontalFlip(),
        T.RandomVerticalFlip(p=0.2),
        T.RandomRotation(25),
        T.ColorJitter(0.4, 0.4, 0.3, 0.03),
        RandomJpeg(p=0.5),
        T.RandomApply([T.GaussianBlur(5, sigma=(0.1, 2.0))], p=0.2),
        T.ToTensor(),
        T.Normalize(MEAN, STD),
        T.RandomErasing(p=0.25, scale=(0.02, 0.15)),
    ])


def eval_tf(size: int):
    return T.Compose([T.Lambda(lambda im: eval_resize_crop(im, size)), T.ToTensor(), T.Normalize(MEAN, STD)])


def macro_f1(y_true: np.ndarray, y_pred: np.ndarray, n: int) -> float:
    f1s = []
    for c in range(n):
        tp = np.sum((y_pred == c) & (y_true == c))
        fp = np.sum((y_pred == c) & (y_true != c))
        fn = np.sum((y_pred != c) & (y_true == c))
        if tp + fp + fn == 0:
            continue
        f1s.append(2 * tp / (2 * tp + fp + fn))
    return float(np.mean(f1s)) if f1s else 0.0


@torch.no_grad()
def predict_logits(model, loader, device) -> tuple[np.ndarray, np.ndarray]:
    model.eval()
    logits, ys = [], []
    for x, y in loader:
        logits.append(model(x.to(device)).float().cpu())
        ys.append(y)
    return torch.cat(logits).numpy(), torch.cat(ys).numpy()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--splits", type=Path, default=ROOT / "data" / "splits")
    ap.add_argument("--out", type=Path, default=ROOT / "runs" / "latest")
    ap.add_argument("--model", default="efficientnet_b0")
    ap.add_argument("--img", type=int, default=224)
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--patience", type=int, default=5)
    ap.add_argument("--no-pretrained", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="debug: use only N images per split")
    ap.add_argument("--purpose", choices=["all", "pretrain", "finetune"], default="all",
                    help="pretrain = laboratoriya rasmlari (PlantVillage), finetune = dala rasmlari (2-qoida)")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    import timm

    seed_everything(args.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    labels = load_labels(args.splits)
    index = {lab["disease_id"]: i for i, lab in enumerate(labels)}
    rows = {s: read_csv(args.splits / f"{s}.csv") for s in ("train", "val")}
    if args.purpose != "all":
        rows = {s: [r for r in rs if r.get("purpose", "finetune") == args.purpose] for s, rs in rows.items()}
    if args.limit:
        rows = {s: r[: args.limit] for s, r in rows.items()}
    train_ds = CsvDataset(rows["train"], index, train_tf(args.img), args.img)
    val_ds = CsvDataset(rows["val"], index, eval_tf(args.img), args.img)
    print(f"device={device} classes={len(labels)} train={len(train_ds)} val={len(val_ds)}")

    counts = np.bincount([index[r["disease_id"]] for r in train_ds.rows], minlength=len(labels)).astype(np.float32)
    weights = torch.tensor(counts.sum() / np.maximum(counts, 1) / len(labels), dtype=torch.float32, device=device)
    train_dl = DataLoader(train_ds, batch_size=args.batch, shuffle=True, num_workers=args.workers, drop_last=False)
    val_dl = DataLoader(val_ds, batch_size=args.batch, shuffle=False, num_workers=args.workers)

    model = timm.create_model(args.model, pretrained=not args.no_pretrained, num_classes=len(labels)).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.05)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, args.epochs))
    loss_fn = nn.CrossEntropyLoss(weight=weights, label_smoothing=0.1)
    scaler = torch.amp.GradScaler("cuda", enabled=device == "cuda")

    args.out.mkdir(parents=True, exist_ok=True)
    best, bad, log = -1.0, 0, []
    for epoch in range(1, args.epochs + 1):
        model.train()
        t0, total = time.time(), 0.0
        for x, y in train_dl:
            x, y = x.to(device), y.to(device)
            opt.zero_grad(set_to_none=True)
            with torch.autocast(device_type=device, enabled=device == "cuda"):
                loss = loss_fn(model(x), y)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            total += loss.item() * len(y)
        sched.step()
        logits, ys = predict_logits(model, val_dl, device)
        preds = logits.argmax(1) if len(logits) else np.array([])
        acc = float((preds == ys).mean()) if len(ys) else 0.0
        f1 = macro_f1(ys, preds, len(labels)) if len(ys) else 0.0
        entry = {"epoch": epoch, "train_loss": total / max(1, len(train_ds)), "val_acc": acc, "val_macro_f1": f1,
                 "sec": round(time.time() - t0, 1)}
        log.append(entry)
        print(entry)
        if f1 > best:
            best, bad = f1, 0
            torch.save({"model": args.model, "img": args.img, "labels": labels, "state_dict": model.state_dict()},
                       args.out / "best.pt")
        else:
            bad += 1
            if bad >= args.patience:
                print("early stopping")
                break
    (args.out / "train_log.json").write_text(json.dumps({"args": {k: str(v) for k, v in vars(args).items()},
                                                         "log": log, "best_val_macro_f1": best}, indent=2))
    print(f"best val macro-F1 = {best:.4f} -> {args.out / 'best.pt'}")


if __name__ == "__main__":
    main()
