import redis

from .config import REDIS_URL

_r = redis.Redis.from_url(REDIS_URL)


def mark_unavailable(book_id):
    _r.set(f"book:{book_id}:available", 0)


def mark_available(book_id):
    _r.set(f"book:{book_id}:available", 1)
