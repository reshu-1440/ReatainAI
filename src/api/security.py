"""API key generation, HMAC-SHA256 hashing, rate limiting, and auth dependencies (RET-032)."""

from __future__ import annotations

from collections import defaultdict, deque
import hashlib
import hmac
import secrets
import time
from typing import Deque, Dict

from fastapi import HTTPException, status


KEY_PREFIX = "ret_"


def generate_raw_api_key() -> str:
    """Generate a high-entropy API key shown once at creation time."""
    return f"{KEY_PREFIX}{secrets.token_urlsafe(32)}"


def extract_key_prefix(raw_key: str) -> str:
    """Return a non-secret prefix for admin identification in UI/tables."""
    return raw_key[:12]


def hash_api_key(raw_key: str, secret: str) -> str:
    """Compute keyed HMAC-SHA256 hex digest of an API key for storage at rest."""
    return hmac.new(
        key=secret.encode("utf-8"),
        msg=raw_key.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).hexdigest()


def verify_constant_time(candidate: str, expected: str) -> bool:
    """Compare secrets/hashes in constant time to prevent timing attacks."""
    return hmac.compare_digest(candidate.encode("utf-8"), expected.encode("utf-8"))


class SlidingWindowRateLimiter:
    """In-memory per-key 60-second sliding-window rate limiter."""

    def __init__(self, max_requests_per_minute: int = 60) -> None:
        self.max_requests_per_minute = max_requests_per_minute
        self._buckets: Dict[int, Deque[float]] = defaultdict(deque)

    def check_and_record(self, key_id: int) -> None:
        """Raise HTTP 429 if key_id exceeded max_requests_per_minute in last 60s."""
        if self.max_requests_per_minute <= 0:
            return
        now = time.monotonic()
        cutoff = now - 60.0
        bucket = self._buckets[key_id]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="API key rate limit exceeded. Please retry shortly.",
            )
        bucket.append(now)
