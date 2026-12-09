"""Fixed-window rate limiter. Redis when REDIS_URL is set (shared across workers), in-process otherwise."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass

from app.core.redis_client import get_redis


@dataclass
class Hit:
    allowed: bool
    retry_after: int


_lock = threading.Lock()
_memory: dict[str, tuple[int, float]] = {}


def hit(key: str, limit: int, window_sec: int) -> Hit:
    if limit <= 0:
        return Hit(True, 0)
    now = time.time()
    window = int(now // window_sec)
    retry_after = max(1, int((window + 1) * window_sec - now))
    r = get_redis()
    if r is not None:
        k = f"rl:{key}:{window}"
        count = r.incr(k)
        if count == 1:
            r.expire(k, window_sec + 1)
        return Hit(count <= limit, retry_after if count > limit else 0)
    with _lock:
        count, w = _memory.get(key, (0, -1))
        if w != window:
            count = 0
        count += 1
        _memory[key] = (count, window)
    return Hit(count <= limit, retry_after if count > limit else 0)


def reset_memory() -> None:
    with _lock:
        _memory.clear()
