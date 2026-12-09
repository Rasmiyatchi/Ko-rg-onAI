"""Deterministic fake engine for local demos and automated tests without a Gemini key.

Forbidden in prod (Settings.validate_for_runtime). The UI marks results produced by it as "MOCK".
"""

from __future__ import annotations

import hashlib

from app.engines.base import EngineResult, Label, Prediction


class MockEngine:
    name = "mock"
    version = "mock-1"
    available = True

    def predict(self, images: list[bytes], candidates: list[Label]) -> EngineResult:
        h = hashlib.sha256(b"".join(images)).digest()
        diseases = [c for c in candidates]
        res = EngineResult(engine=self.name, version=self.version, latency_ms=5)
        if not diseases:
            return res
        first = diseases[h[0] % len(diseases)]
        second = diseases[h[1] % len(diseases)]
        conf = 0.55 + (h[2] / 255) * 0.42  # 0.55 .. 0.97 -> exercises both "confident" and "not detected"
        res.top_k = [Prediction(first.crop_id, first.disease_id, round(conf, 3))]
        if second.disease_id != first.disease_id:
            res.top_k.append(Prediction(second.crop_id, second.disease_id, round((1 - conf) * 0.7, 3)))
        res.reasoning_short = "MOCK: bu sinov natijasi, haqiqiy tashxis emas."
        return res
