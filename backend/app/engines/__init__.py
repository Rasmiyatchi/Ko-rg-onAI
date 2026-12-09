"""Engine factory. The active engine is chosen by DIAGNOSIS_ENGINE=gemini|local|hybrid (|mock in dev/test)."""

from __future__ import annotations

from app.config import get_settings
from app.engines.base import DiagnosisEngine

_override: DiagnosisEngine | None = None


def set_engine_override(engine: DiagnosisEngine | None) -> None:
    """Tests inject fake engines here."""
    global _override
    _override = engine


def get_engine() -> DiagnosisEngine:
    if _override is not None:
        return _override
    from app.engines.gemini import GeminiEngine
    from app.engines.hybrid import HybridEngine
    from app.engines.local import LocalEngine
    from app.engines.mock import MockEngine

    kind = get_settings().diagnosis_engine
    if kind == "mock":
        return MockEngine()
    if kind == "local":
        return LocalEngine()
    if kind == "hybrid":
        return HybridEngine(LocalEngine(), GeminiEngine())
    return GeminiEngine()
