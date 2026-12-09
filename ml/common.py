"""Shared helpers for the training pipeline. Preprocessing MUST match backend/app/engines/local.py."""

from __future__ import annotations

import csv
import io
import json
import random
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def load_labels(splits_dir: Path) -> list[dict]:
    return json.loads((splits_dir / "labels.json").read_text(encoding="utf-8"))


def dhash(img: Image.Image, size: int = 8) -> int:
    """64-bit difference hash (perceptual): robust to resize / re-encoding, cheap to compute."""
    g = img.convert("L").resize((size + 1, size), Image.Resampling.LANCZOS)
    a = np.asarray(g, dtype=np.int16)
    bits = (a[:, 1:] > a[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def eval_resize_crop(img: Image.Image, size: int = 224) -> Image.Image:
    """Shorter side -> size*1.14, then centre crop. Identical to LocalEngine._preprocess."""
    img = img.convert("RGB")
    w, h = img.size
    scale = size * 1.14 / min(w, h)
    img = img.resize((max(size, round(w * scale)), max(size, round(h * scale))), Image.Resampling.BILINEAR)
    w, h = img.size
    left, top = (w - size) // 2, (h - size) // 2
    return img.crop((left, top, left + size, top + size))


class RandomJpeg:
    """Simulates phone-camera compression artifacts."""

    def __init__(self, p: float = 0.5, quality=(30, 90)):
        self.p, self.quality = p, quality

    def __call__(self, img: Image.Image) -> Image.Image:
        if random.random() > self.p:
            return img
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=random.randint(*self.quality))
        buf.seek(0)
        return Image.open(buf).convert("RGB")


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch

        torch.manual_seed(seed)
    except ImportError:
        pass
