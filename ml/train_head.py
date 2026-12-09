"""CPU-friendly transfer learning: frozen ImageNet backbone + trained classifier head ("linear probe").

    python ml/train_head.py --model efficientnet_b0 --views 2          # ~25 img/s per view on a laptop CPU
    python ml/calibrate.py && python ml/evaluate.py && python ml/export_onnx.py --version 0.1

Why: full fine-tuning on this machine (no CUDA) costs ~75 min per epoch. Here the backbone runs forward only,
once per image and view; features are cached in chunks (an interrupted run resumes), and the head trains in
seconds. The checkpoint has the same format as train.py (best.pt), so calibrate / evaluate / export_onnx and the
backend LocalEngine work unchanged. Fine-tune the whole network later on a GPU with train.py.

Model selection uses macro-F1 on the FIELD part of val (purpose=finetune): lab photos (PlantVillage) are pretrain
only and would make the number look better than it is (KORGON_DATASETS_TZ rule 2). The honest final number still
comes only from field_test (TZ 5.2).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from common import MEAN, ROOT, STD, eval_resize_crop, load_labels, read_csv, seed_everything
from PIL import Image
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms as T

CHUNK = 2048  # images per cached feature file


class Rows(Dataset):
    def __init__(self, rows: list[dict], tf):
        self.rows, self.tf = rows, tf

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, i: int):
        with Image.open(self.rows[i]["path"]) as im:
            im.draft("RGB", (448, 448))  # JPEG: decode at a smaller scale (interim images are <= 1024 px)
            return self.tf(im.convert("RGB"))


class EvalResizeCrop:
    """Picklable (Windows DataLoader workers use spawn): same preprocessing as the backend LocalEngine."""

    def __init__(self, size: int):
        self.size = size

    def __call__(self, im):
        return eval_resize_crop(im, self.size)


def view_tf(view: int, size: int):
    """view 0 = exactly the inference preprocessing; view >= 1 = a light augmentation (flip, crop, colour)."""
    if view == 0:
        return T.Compose([EvalResizeCrop(size), T.ToTensor(), T.Normalize(MEAN, STD)])
    return T.Compose([
        T.RandomResizedCrop(size, scale=(0.6, 1.0)),
        T.RandomHorizontalFlip(),
        T.ColorJitter(0.3, 0.3, 0.2, 0.02),
        T.ToTensor(),
        T.Normalize(MEAN, STD),
    ])


@torch.inference_mode()
def extract(model, rows: list[dict], view: int, size: int, cache: Path, tag: str, workers: int, batch: int) -> np.ndarray:
    """Pre-logit features for rows, cached in chunks: cache/<tag>_v<view>_<k>.npy (resumable)."""
    cache.mkdir(parents=True, exist_ok=True)
    parts = []
    n_chunks = (len(rows) + CHUNK - 1) // CHUNK
    torch.manual_seed(1000 + view)
    for k in range(n_chunks):
        f = cache / f"{tag}_v{view}_{k:03d}.npy"
        sub = rows[k * CHUNK:(k + 1) * CHUNK]
        if f.exists() and np.load(f, mmap_mode="r").shape[0] == len(sub):
            parts.append(np.load(f))
            continue
        t0, feats = time.time(), []
        dl = DataLoader(Rows(sub, view_tf(view, size)), batch_size=batch, num_workers=workers,
                        persistent_workers=False)
        for x in dl:
            feats.append(model.forward_head(model.forward_features(x), pre_logits=True).float().numpy())
        arr = np.concatenate(feats).astype(np.float16)
        np.save(f, arr)
        parts.append(arr)
        print(f"  {tag} view {view}: {min((k + 1) * CHUNK, len(rows))}/{len(rows)} "
              f"({len(sub) / (time.time() - t0):.0f} rasm/s)", flush=True)
    return np.concatenate(parts) if parts else np.zeros((0, 0), np.float16)


def macro_f1(y: np.ndarray, p: np.ndarray, n: int) -> float:
    f1s = []
    for c in range(n):
        tp, fp, fn = np.sum((p == c) & (y == c)), np.sum((p == c) & (y != c)), np.sum((p != c) & (y == c))
        if tp + fp + fn:
            f1s.append(2 * tp / (2 * tp + fp + fn))
    return float(np.mean(f1s)) if f1s else 0.0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--splits", type=Path, default=ROOT / "data" / "splits")
    ap.add_argument("--out", type=Path, default=ROOT / "runs" / "latest")
    ap.add_argument("--model", default="efficientnet_b0")
    ap.add_argument("--img", type=int, default=224)
    ap.add_argument("--views", type=int, default=2, help="train views per image (1 = no augmentation)")
    ap.add_argument("--epochs", type=int, default=60)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--batch", type=int, default=32, help="feature extraction batch")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--threads", type=int, default=0, help="torch CPU threads (0 = all)")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    import timm

    seed_everything(args.seed)
    if args.threads:
        torch.set_num_threads(args.threads)
    labels = load_labels(args.splits)
    index = {lab["disease_id"]: i for i, lab in enumerate(labels)}
    rows = {s: [r for r in read_csv(args.splits / f"{s}.csv") if r["disease_id"] in index] for s in ("train", "val")}
    print(f"sinflar={len(labels)} train={len(rows['train'])} val={len(rows['val'])} "
          f"(dala val={sum(r.get('purpose') == 'finetune' for r in rows['val'])})")

    model = timm.create_model(args.model, pretrained=True, num_classes=len(labels)).eval()
    key = hashlib.sha1(f"{args.model}|{args.img}|{[r['path'] for r in rows['train']][:5]}|{len(rows['train'])}|"
                       f"{len(rows['val'])}".encode()).hexdigest()[:10]
    cache = args.out / f"features-{key}"
    t0 = time.time()
    xtr = [extract(model, rows["train"], v, args.img, cache, "train", args.workers, args.batch) for v in range(args.views)]
    xva = extract(model, rows["val"], 0, args.img, cache, "val", args.workers, args.batch)
    print(f"xususiyatlar tayyor: {time.time() - t0:.0f} s")

    ytr = np.array([index[r["disease_id"]] for r in rows["train"]] * args.views)
    yva = np.array([index[r["disease_id"]] for r in rows["val"]])
    field_va = np.array([r.get("purpose") == "finetune" for r in rows["val"]])
    Xtr = torch.tensor(np.concatenate(xtr), dtype=torch.float32)
    Xva = torch.tensor(xva, dtype=torch.float32)
    Ytr = torch.tensor(ytr)

    head = model.get_classifier()
    head_new = nn.Linear(Xtr.shape[1], len(labels))
    counts = np.bincount(ytr, minlength=len(labels)).astype(np.float32)
    weights = torch.tensor((counts.sum() / np.maximum(counts, 1) / len(labels)) ** 0.5, dtype=torch.float32)
    loss_fn = nn.CrossEntropyLoss(weight=weights, label_smoothing=0.1)
    opt = torch.optim.AdamW(head_new.parameters(), lr=args.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.epochs)
    g = torch.Generator().manual_seed(args.seed)
    best, best_state, log = (-1.0, -1.0), None, []
    for epoch in range(1, args.epochs + 1):
        head_new.train()
        perm = torch.randperm(len(Xtr), generator=g)
        total = 0.0
        for i in range(0, len(perm), 512):
            b = perm[i:i + 512]
            opt.zero_grad(set_to_none=True)
            loss = loss_fn(head_new(Xtr[b]), Ytr[b])
            loss.backward()
            opt.step()
            total += loss.item() * len(b)
        sched.step()
        head_new.eval()
        with torch.no_grad():
            pred = head_new(Xva).argmax(1).numpy()
        f1_all = macro_f1(yva, pred, len(labels))
        f1_field = macro_f1(yva[field_va], pred[field_va], len(labels)) if field_va.any() else f1_all
        entry = {"epoch": epoch, "loss": round(total / len(perm), 4), "val_acc": round(float((pred == yva).mean()), 4),
                 "val_macro_f1": round(f1_all, 4), "field_val_acc": round(float((pred[field_va] == yva[field_va]).mean()), 4),
                 "field_val_macro_f1": round(f1_field, 4)}
        log.append(entry)
        if epoch % 5 == 0 or epoch == 1:
            print(entry, flush=True)
        if (f1_field, f1_all) > best:  # field macro-F1 first; ties broken by all-val macro-F1
            best, best_state = (f1_field, f1_all), {k: v.clone() for k, v in head_new.state_dict().items()}

    head.weight.data.copy_(best_state["weight"])
    head.bias.data.copy_(best_state["bias"])
    args.out.mkdir(parents=True, exist_ok=True)
    torch.save({"model": args.model, "img": args.img, "labels": labels, "state_dict": model.state_dict(),
                "train_mode": "frozen-backbone linear probe (train_head.py)"}, args.out / "best.pt")
    best_entry = max(log, key=lambda e: (e["field_val_macro_f1"], e["val_macro_f1"]))
    (args.out / "train_log.json").write_text(json.dumps({
        "args": {k: str(v) for k, v in vars(args).items()}, "mode": "frozen backbone + linear head",
        "best": best_entry, "log": log}, indent=2), encoding="utf-8")
    print(f"eng yaxshi (dala val macro-F1): {best_entry} -> {args.out / 'best.pt'}")


if __name__ == "__main__":
    main()
