"""Local ONNX engine (TZ 4.2, 5.4). CPU only; no GPU needed in production.

Expects next to `LOCAL_MODEL_PATH` (e.g. models/model_v0.1.onnx) a model card
`model_v0.1.json` produced by ml/export_onnx.py:
    {"version": "0.1", "input_size": 224, "mean": [...], "std": [...], "temperature": 1.3,
     "labels": [{"crop_id": "tomato", "disease_id": "tomato-late-blight"}, ...]}
"""

from __future__ import annotations

import io
import json
import logging
import time
from pathlib import Path

import numpy as np
from PIL import Image

from app.config import get_settings
from app.engines.base import ERR_INTERNAL, ERR_UNAVAILABLE, EngineResult, Label, Prediction

log = logging.getLogger("korgon.local")


def softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - x.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


class LocalEngine:
    name = "local"

    def __init__(self, model_path: str | None = None) -> None:
        path = model_path or get_settings().local_model_path
        self.model_path = Path(path) if path else None
        self._session = None
        self._card: dict | None = None

    @property
    def card(self) -> dict | None:
        if self._card is None and self.model_path is not None:
            card_path = self.model_path.with_suffix(".json")
            if card_path.exists():
                self._card = json.loads(card_path.read_text(encoding="utf-8"))
        return self._card

    @property
    def available(self) -> bool:
        return bool(self.model_path and self.model_path.exists() and self.card)

    @property
    def version(self) -> str:
        return f"local-{self.card['version']}" if self.available and self.card else "local-none"

    def _get_session(self):
        if self._session is None:
            import onnxruntime as ort

            self._session = ort.InferenceSession(str(self.model_path), providers=["CPUExecutionProvider"])
        return self._session

    def _preprocess(self, data: bytes) -> np.ndarray:
        card = self.card or {}
        size = int(card.get("input_size", 224))
        mean = np.array(card.get("mean", [0.485, 0.456, 0.406]), dtype=np.float32)
        std = np.array(card.get("std", [0.229, 0.224, 0.225]), dtype=np.float32)
        img = Image.open(io.BytesIO(data)).convert("RGB")
        # resize shorter side then centre-crop — must match ml/train.py eval transform
        w, h = img.size
        scale = size * 1.14 / min(w, h)
        img = img.resize((max(size, round(w * scale)), max(size, round(h * scale))), Image.Resampling.BILINEAR)
        w, h = img.size
        left, top = (w - size) // 2, (h - size) // 2
        img = img.crop((left, top, left + size, top + size))
        arr = (np.asarray(img, dtype=np.float32) / 255.0 - mean) / std
        return arr.transpose(2, 0, 1)  # CHW

    def predict(self, images: list[bytes], candidates: list[Label]) -> EngineResult:
        t0 = time.perf_counter()
        res = EngineResult(engine=self.name, version=self.version)
        if not self.available:
            res.error = ERR_UNAVAILABLE
            return res
        try:
            card = self.card or {}
            labels = card["labels"]
            temperature = float(card.get("temperature", 1.0)) or 1.0
            sess = self._get_session()
            batch = np.stack([self._preprocess(b) for b in images]).astype(np.float32)
            logits = sess.run(None, {sess.get_inputs()[0].name: batch})[0]
            probs = softmax(logits / temperature).mean(axis=0)  # average over the photos
            allowed = {c.disease_id for c in candidates}
            idx = [i for i, lab in enumerate(labels) if lab["disease_id"] in allowed]
            # Conditioning on the farmer's crop: P(label | crop) = p / mass. If the model itself puts less than half
            # of the probability on that crop (the photo looks like something else), confidence is not inflated:
            # we divide by at least 0.5. Without a chosen crop every label is allowed, mass = 1, nothing changes.
            mass = float(sum(probs[i] for i in idx))
            res.details["crop_mass"] = round(mass, 4)
            for i in sorted(idx, key=lambda i: float(probs[i]), reverse=True)[:3]:
                lab = labels[i]
                conf = min(1.0, float(probs[i]) / max(mass, 0.5))
                res.top_k.append(Prediction(lab["crop_id"], lab["disease_id"], round(conf, 4)))
        except Exception:  # noqa: BLE001
            log.exception("local engine failed")
            res.error = ERR_INTERNAL
        res.latency_ms = int((time.perf_counter() - t0) * 1000)
        return res
