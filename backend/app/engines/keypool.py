"""Gemini API key pool with failover (owner decision 2026-12-02: paid primary key + backup keys).

Keys are tried in the configured order (first = primary, normally a billing-enabled project).
* 429 / quota exhausted  -> the key cools down (Google's retryDelay, 1 h for daily quotas) and the next key is used
* invalid / revoked / no permission (400 API_KEY_INVALID, 401, 403) -> the key is parked for 1 h, next key is used
* 5xx (model overloaded) -> not the key's fault: same key, exponential backoff
* each key has its own requests-per-minute throttle (GEMINI_RPM)

Google applies rate limits per Google Cloud project, not per key: backup keys only help if they belong to
different projects. Do not use extra accounts to get around free-tier limits (Google APIs Terms of Service).

Key state lives in Redis (shared by backend, worker and bot); raw keys are never stored or logged —
only a SHA-256 fingerprint and the last 4 characters.
"""

from __future__ import annotations

import hashlib
import logging
import re
import threading
import time
from collections.abc import Callable
from typing import TypeVar

from app.config import get_settings
from app.core import ratelimit
from app.core.redis_client import get_redis

log = logging.getLogger("korgon.gemini.keys")
T = TypeVar("T")

INVALID_COOLDOWN_SEC = 3600
DAILY_QUOTA_COOLDOWN_SEC = 3600
DEFAULT_QUOTA_COOLDOWN_SEC = 60
MAX_WAIT_FOR_SHORT_COOLDOWN_SEC = 20  # if every key is cooling for at most this long, wait instead of failing
MAX_TOTAL_WAIT_SEC = 90

_mem_lock = threading.Lock()
_mem_cool: dict[str, tuple[float, str]] = {}


class NoKeyAvailable(Exception):
    """All keys are cooling down / invalid, or none configured."""


def fingerprint(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()[:12]


def classify(exc: Exception) -> tuple[str, float]:
    """-> ("quota" | "invalid" | "server" | "other", cooldown seconds)."""
    code = getattr(exc, "code", None)
    text = f"{getattr(exc, 'status', '')} {getattr(exc, 'message', '')} {getattr(exc, 'details', '')} {exc}"
    if code == 429 or "RESOURCE_EXHAUSTED" in text:
        if re.search(r"per ?day|PerDay|daily", text, re.I):
            return "quota", DAILY_QUOTA_COOLDOWN_SEC
        m = re.search(r"retryDelay['\"]?\s*[:=]\s*['\"]?(\d+(?:\.\d+)?)s", text)
        return "quota", float(m.group(1)) if m else DEFAULT_QUOTA_COOLDOWN_SEC
    if code in (401, 403) or (code == 400 and re.search(r"API_KEY_INVALID|API key not valid|API key expired", text)):
        return "invalid", INVALID_COOLDOWN_SEC
    if code is not None and code >= 500:
        return "server", 0
    return "other", 0


class KeyPool:
    def __init__(self, keys: list[str] | None = None):
        raw = keys if keys is not None else get_settings().gemini_keys
        self.keys = list(dict.fromkeys(k.strip() for k in raw if k and k.strip()))

    def __len__(self) -> int:
        return len(self.keys)

    def label(self, key: str) -> str:
        return f"#{self.keys.index(key) + 1} …{key[-4:]}"

    # ---------------------------------------------------------------- shared cooldown state
    def _cool_until(self, key: str) -> tuple[float, str]:
        fp = fingerprint(key)
        r = get_redis()
        if r is not None:
            v = r.get(f"gemini:cool:{fp}")
            if not v:
                return 0.0, ""
            until, _, reason = v.decode().partition("|")
            return float(until), reason
        with _mem_lock:
            return _mem_cool.get(fp, (0.0, ""))

    def cool(self, key: str, seconds: float, reason: str) -> None:
        until = time.time() + seconds
        fp = fingerprint(key)
        r = get_redis()
        if r is not None:
            r.set(f"gemini:cool:{fp}", f"{until}|{reason}", ex=max(1, int(seconds) + 1))
        else:
            with _mem_lock:
                _mem_cool[fp] = (until, reason)
        log.warning("gemini key %s: %s, paused for %ds", self.label(key), reason, int(seconds))

    def status(self) -> list[dict]:
        now = time.time()
        out = []
        for k in self.keys:
            until, reason = self._cool_until(k)
            cooling = until > now
            out.append({
                "label": self.label(k),
                "status": ("invalid" if reason == "invalid" else "cooling") if cooling else "ok",
                "seconds_left": int(until - now) if cooling else 0,
            })
        return out

    # ---------------------------------------------------------------- selection
    def _acquire(self, rpm: int) -> str:
        """First key (in priority order) that is not cooling down and has RPM capacity; waits a bounded time."""
        if not self.keys:
            raise NoKeyAvailable("no Gemini API key configured")
        waited = 0.0
        while True:
            now = time.time()
            ready = [k for k in self.keys if self._cool_until(k)[0] <= now]
            rpm_waits = []
            for k in ready:
                h = ratelimit.hit(f"gemini:rpm:{fingerprint(k)}", rpm, 60)
                if h.allowed:
                    return k
                rpm_waits.append(h.retry_after)
            if rpm_waits:
                wait = min(rpm_waits)
            else:
                soonest = min(self._cool_until(k)[0] for k in self.keys) - now
                if soonest > MAX_WAIT_FOR_SHORT_COOLDOWN_SEC:
                    raise NoKeyAvailable("all Gemini keys are paused")
                wait = max(0.5, soonest)
            if waited + wait > MAX_TOTAL_WAIT_SEC:
                raise NoKeyAvailable("Gemini keys busy")
            time.sleep(wait)
            waited += wait

    def run(self, fn: Callable[[str], T]) -> T:
        """Call fn(key) with failover. Raises NoKeyAvailable when nothing can serve the request,
        re-raises non-retryable provider errors."""
        s = get_settings()
        server_attempts = 0
        for _ in range(len(self.keys) * 2 + s.gemini_max_retries + 2):
            key = self._acquire(s.gemini_rpm)
            try:
                return fn(key)
            except Exception as exc:  # noqa: BLE001 — classified below
                kind, cooldown = classify(exc)
                if kind in ("quota", "invalid"):
                    self.cool(key, cooldown, "invalid" if kind == "invalid" else "quota")
                    continue
                if kind == "server":
                    server_attempts += 1
                    if server_attempts > s.gemini_max_retries:
                        raise NoKeyAvailable("Gemini overloaded") from exc
                    wait = s.gemini_backoff_base_sec * (2 ** (server_attempts - 1))
                    log.warning("gemini %s on key %s, retry %d in %.1fs", getattr(exc, "code", "?"), self.label(key),
                                server_attempts, wait)
                    time.sleep(wait)
                    continue
                raise
        raise NoKeyAvailable("Gemini failover exhausted")


def reset_memory() -> None:
    with _mem_lock:
        _mem_cool.clear()
