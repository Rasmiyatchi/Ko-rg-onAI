from __future__ import annotations

from functools import lru_cache

from app.config import get_settings


@lru_cache
def _client(url: str):
    import redis

    return redis.Redis.from_url(url)


def get_redis():
    url = get_settings().redis_url
    return _client(url) if url else None
