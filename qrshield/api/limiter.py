"""Small in-process rate limiter (sliding window per client key)."""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from .errors import AppError


class RateLimiter:
    def __init__(self, window_seconds: float = 60.0):
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int) -> None:
        now = time.monotonic()
        with self._lock:
            q = self._hits[key]
            while q and now - q[0] > self.window:
                q.popleft()
            if len(q) >= limit:
                raise AppError(429, "rate_limited", "Too many requests. Please wait a moment and try again.")
            q.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


scan_limiter = RateLimiter()
auth_limiter = RateLimiter()
