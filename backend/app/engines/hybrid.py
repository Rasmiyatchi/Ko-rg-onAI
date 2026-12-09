"""Hybrid routing (TZ 4.5). Steps 1 (quality) and 2 (cache) happen in the diagnosis service.

3. Local model (if present):  conf >= HIGH -> answer (Gemini not called)
                              conf <  HIGH -> Gemini is called too
4. Both called:  same disease -> confidence raised (noisy-OR, capped at 0.99)
                 different    -> "uncertain" + top-2, needs_review=True
5. Neither above LOW -> "not detected" (decided by the service from top-1)

Without a local model `hybrid` simply runs Gemini — switching modes needs no code change.
"""

from __future__ import annotations

import time

from app.config import get_settings
from app.engines.base import UNKNOWN, DiagnosisEngine, EngineResult, Label, Prediction


def _merge(a: list[Prediction], b: list[Prediction], boost: Prediction | None = None) -> list[Prediction]:
    best: dict[str, Prediction] = {}
    for p in a + b:
        cur = best.get(p.disease_id)
        if cur is None or p.confidence > cur.confidence:
            best[p.disease_id] = Prediction(p.crop_id, p.disease_id, p.confidence)
    if boost is not None:
        best[boost.disease_id] = boost
    return sorted(best.values(), key=lambda p: p.confidence, reverse=True)[:3]


class HybridEngine:
    name = "hybrid"

    def __init__(self, local: DiagnosisEngine, gemini: DiagnosisEngine) -> None:
        self.local = local
        self.gemini = gemini
        self.settings = get_settings()

    @property
    def available(self) -> bool:
        return self.local.available or self.gemini.available

    @property
    def version(self) -> str:
        lv = self.local.version if self.local.available else "none"
        return f"hybrid[{lv}|{self.gemini.version}]"

    def predict(self, images: list[bytes], candidates: list[Label]) -> EngineResult:
        t0 = time.perf_counter()
        high, low = self.settings.conf_high, self.settings.conf_low
        out = EngineResult(engine=self.name, version=self.version)

        lr: EngineResult | None = None
        if self.local.available:
            lr = self.local.predict(images, candidates)
            out.details["local"] = lr.summary()
            if lr.ok and lr.top1 and lr.top1.confidence >= high:
                out.top_k = lr.top_k
                out.details["route"] = "local_high"
                out.latency_ms = int((time.perf_counter() - t0) * 1000)
                return out

        gr = self.gemini.predict(images, candidates)
        out.details["gemini"] = gr.summary()
        out.reasoning_short = gr.reasoning_short

        local_ok = lr is not None and lr.ok and lr.top1 is not None
        if not gr.ok:
            if local_ok and lr.top1.confidence >= low:  # type: ignore[union-attr]
                # Gemini unavailable/busy: answer from the local model but ask an agronomist to check.
                out.top_k = lr.top_k  # type: ignore[union-attr]
                out.needs_review = True
                out.details["route"] = "local_fallback"
            else:
                out.error = gr.error
                out.details["route"] = "failed"
        elif not gr.is_plant:
            out.is_plant = False
            out.details["route"] = "gemini_not_plant"
        elif not local_ok:
            out.top_k = gr.top_k
            out.details["route"] = "gemini_only"
        else:
            g1, l1 = gr.top1, lr.top1  # type: ignore[union-attr]
            if g1 is not None and l1 is not None and g1.disease_id == l1.disease_id and g1.disease_id != UNKNOWN:
                conf = min(0.99, 1 - (1 - g1.confidence) * (1 - l1.confidence))
                boosted = Prediction(g1.crop_id, g1.disease_id, round(conf, 4))
                out.top_k = _merge(lr.top_k, gr.top_k, boost=boosted)  # type: ignore[union-attr]
                out.details["route"] = "agree"
            else:
                merged = _merge(lr.top_k, [p for p in gr.top_k if p.disease_id != UNKNOWN])  # type: ignore[union-attr]
                out.top_k = merged
                best = merged[0].confidence if merged else 0.0
                if best >= low:
                    out.uncertain = True
                    out.needs_review = True
                    out.top_k = merged[:2]
                    out.details["route"] = "disagree"
                else:
                    out.details["route"] = "both_low"

        out.latency_ms = int((time.perf_counter() - t0) * 1000)
        return out
