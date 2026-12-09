"""Diagnosis engine interface (TZ 4.2).

Deviation from the TZ signature: `predict` takes a list of images (M2 allows one or more photos
of the same plant). Engines receive already pre-processed JPEG bytes without EXIF.

Ids at this layer are stable slugs (`crop_id="tomato"`, `disease_id="tomato-late-blight"`),
not database ids — the same slugs are used in prompts, model label files and `ml/taxonomy.csv`.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Protocol

UNKNOWN = "unknown"

ERR_BUSY = "busy"  # rate limit / overload — user sees "Hozir band"
ERR_INVALID = "invalid_response"
ERR_UNAVAILABLE = "unavailable"  # engine not configured (no key / no model file)
ERR_INTERNAL = "error"


@dataclass(frozen=True)
class Label:
    crop_id: str
    disease_id: str
    crop_name: str
    disease_name: str
    name_en: str = ""
    scientific_name: str = ""


@dataclass
class Prediction:
    crop_id: str
    disease_id: str
    confidence: float


@dataclass
class EngineResult:
    engine: str
    version: str
    top_k: list[Prediction] = field(default_factory=list)
    is_plant: bool = True
    reasoning_short: str | None = None
    latency_ms: int = 0
    error: str | None = None
    uncertain: bool = False  # hybrid: engines disagree
    needs_review: bool = False
    details: dict = field(default_factory=dict)  # per-engine summaries (debug / later comparison)
    raw: object | None = None  # not persisted

    @property
    def top1(self) -> Prediction | None:
        return self.top_k[0] if self.top_k else None

    @property
    def ok(self) -> bool:
        return self.error is None

    def summary(self) -> dict:
        return {
            "engine": self.engine,
            "version": self.version,
            "top_k": [asdict(p) for p in self.top_k],
            "is_plant": self.is_plant,
            "latency_ms": self.latency_ms,
            "error": self.error,
        }

    def to_cache(self) -> dict:
        d = self.summary()
        d.update(
            reasoning_short=self.reasoning_short,
            uncertain=self.uncertain,
            needs_review=self.needs_review,
            details=self.details,
        )
        return d

    @classmethod
    def from_cache(cls, d: dict) -> EngineResult:
        return cls(
            engine=d["engine"],
            version=d["version"],
            top_k=[Prediction(**p) for p in d.get("top_k", [])],
            is_plant=d.get("is_plant", True),
            reasoning_short=d.get("reasoning_short"),
            latency_ms=d.get("latency_ms", 0),
            error=d.get("error"),
            uncertain=d.get("uncertain", False),
            needs_review=d.get("needs_review", False),
            details=d.get("details", {}),
        )


class DiagnosisEngine(Protocol):
    name: str

    @property
    def version(self) -> str: ...

    @property
    def available(self) -> bool: ...

    def predict(self, images: list[bytes], candidates: list[Label]) -> EngineResult: ...


def clamp_conf(x: float) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return 0.0
    if v > 1.0:  # model answered in percent
        v = v / 100.0
    return max(0.0, min(1.0, v))
