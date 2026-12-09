"""Gemini vision engine (TZ 4.3).

* key and model name from env only (GEMINI_API_KEY, GEMINI_MODEL)
* closed list of diseases in the prompt + enum-constrained JSON schema; free-text names are rejected
* invalid JSON -> exactly one retry
* several keys with failover (engines/keypool.py): quota/invalid key -> next key; per-key RPM throttle;
  exponential backoff on 5xx
* never asks for treatment or dose
"""

from __future__ import annotations

import json
import logging
import time
from functools import lru_cache
from pathlib import Path

from app.config import get_settings
from app.engines.base import (
    ERR_BUSY,
    ERR_INTERNAL,
    ERR_INVALID,
    ERR_UNAVAILABLE,
    UNKNOWN,
    EngineResult,
    Label,
    Prediction,
    clamp_conf,
)
from app.engines.keypool import KeyPool, NoKeyAvailable

log = logging.getLogger("korgon.gemini")
PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


class InvalidResponse(Exception):
    pass


def make_client(key: str, timeout_sec: int):
    from google import genai
    from google.genai import types

    return genai.Client(api_key=key, http_options=types.HttpOptions(timeout=timeout_sec * 1000))


@lru_cache
def load_prompt(version: str) -> str:
    return (PROMPTS_DIR / f"{version}.txt").read_text(encoding="utf-8")


def render_candidates(candidates: list[Label]) -> str:
    lines = []
    for c in candidates:
        extra = ", ".join(x for x in (c.name_en, c.scientific_name) if x)
        name = f"{c.crop_name} — {c.disease_name}" + (f" ({extra})" if extra else "")
        lines.append(f"{c.crop_id} | {c.disease_id} | {name}")
    return "\n".join(lines)


def parse_response(text: str, candidates: list[Label]) -> tuple[bool, list[Prediction], str | None]:
    """Validate model JSON against the closed list. Raises InvalidResponse."""
    try:
        data = json.loads(text)
    except (TypeError, ValueError) as exc:
        raise InvalidResponse("not json") from exc
    if not isinstance(data, dict) or "predictions" not in data:
        raise InvalidResponse("bad shape")
    by_disease = {c.disease_id: c for c in candidates}
    is_plant = bool(data.get("is_plant", True))
    preds: list[Prediction] = []
    for p in data.get("predictions") or []:
        if not isinstance(p, dict):
            raise InvalidResponse("bad prediction")
        did = str(p.get("disease_id", "")).strip()
        if did == UNKNOWN:
            preds.append(Prediction(UNKNOWN, UNKNOWN, clamp_conf(p.get("confidence", 0))))
            continue
        label = by_disease.get(did)
        if label is None:
            raise InvalidResponse(f"disease outside closed list: {did!r}")
        preds.append(Prediction(label.crop_id, did, clamp_conf(p.get("confidence", 0))))
    preds.sort(key=lambda x: x.confidence, reverse=True)
    reasoning = data.get("reasoning_short")
    return is_plant, preds[:3], (str(reasoning)[:500] if reasoning else None)


class GeminiEngine:
    name = "gemini"

    def __init__(self) -> None:
        self.settings = get_settings()
        self.pool = KeyPool()
        self._clients: dict[str, object] = {}

    @property
    def version(self) -> str:
        return f"{self.settings.gemini_model or 'unset'}+{self.settings.prompt_version}"

    @property
    def available(self) -> bool:
        return bool(len(self.pool) and self.settings.gemini_model)

    def _client_for(self, key: str):
        if key not in self._clients:
            self._clients[key] = make_client(key, self.settings.gemini_timeout_sec)
        return self._clients[key]

    def _schema(self, candidates: list[Label]):
        from google.genai import types

        crop_ids = sorted({c.crop_id for c in candidates}) + [UNKNOWN]
        disease_ids = [c.disease_id for c in candidates] + [UNKNOWN]
        limit = self.settings.gemini_enum_max

        def ids(values: list[str]):
            # Very large enums can be rejected by Gemini as "too many states"; above the limit the closed list is
            # enforced by the prompt + parse_response() (anything outside the list is rejected and retried once).
            if len(values) <= limit:
                return types.Schema(type=types.Type.STRING, enum=values)
            return types.Schema(type=types.Type.STRING)

        pred = types.Schema(
            type=types.Type.OBJECT,
            properties={
                "crop_id": ids(crop_ids),
                "disease_id": ids(disease_ids),
                "confidence": types.Schema(type=types.Type.NUMBER),
            },
            required=["crop_id", "disease_id", "confidence"],
        )
        return types.Schema(
            type=types.Type.OBJECT,
            properties={
                "is_plant": types.Schema(type=types.Type.BOOLEAN),
                "predictions": types.Schema(type=types.Type.ARRAY, items=pred, max_items=3),
                "reasoning_short": types.Schema(type=types.Type.STRING),
            },
            required=["is_plant", "predictions", "reasoning_short"],
        )

    def _call(self, images: list[bytes], candidates: list[Label], key: str) -> str:
        from google.genai import types

        prompt = load_prompt(self.settings.prompt_version).replace("{candidates}", render_candidates(candidates))
        parts = [types.Part.from_bytes(data=img, mime_type="image/jpeg") for img in images]
        parts.append(types.Part.from_text(text="Diagnose this plant using the closed list."))
        resp = self._client_for(key).models.generate_content(
            model=self.settings.gemini_model,
            contents=parts,
            config=types.GenerateContentConfig(
                system_instruction=prompt,
                response_mime_type="application/json",
                response_schema=self._schema(candidates),
                temperature=0.0,
            ),
        )
        return resp.text or ""

    def _call_with_backoff(self, images: list[bytes], candidates: list[Label]) -> str:
        """Per-key throttle + failover between keys (engines/keypool.py)."""
        try:
            return self.pool.run(lambda key: self._call(images, candidates, key))
        except NoKeyAvailable as exc:
            raise _Busy() from exc

    def predict(self, images: list[bytes], candidates: list[Label]) -> EngineResult:
        t0 = time.perf_counter()
        res = EngineResult(engine=self.name, version=self.version)
        if not self.available:
            res.error = ERR_UNAVAILABLE
            return res
        try:
            for attempt in range(2):  # invalid JSON -> one retry (TZ 4.3)
                text = self._call_with_backoff(images, candidates)
                try:
                    res.is_plant, res.top_k, res.reasoning_short = parse_response(text, candidates)
                    break
                except InvalidResponse as exc:
                    log.warning("gemini invalid response (attempt %d): %s", attempt + 1, exc)
                    if attempt == 1:
                        res.error = ERR_INVALID
        except _Busy:
            res.error = ERR_BUSY
        except Exception:  # noqa: BLE001 — never leak provider errors to users
            log.exception("gemini call failed")
            res.error = ERR_INTERNAL
        res.latency_ms = int((time.perf_counter() - t0) * 1000)
        return res


class _Busy(Exception):
    pass
