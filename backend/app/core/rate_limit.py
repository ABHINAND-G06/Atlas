"""Small in-process rate limiter for sensitive Atlas operations.

The limiter is intentionally simple for the MVP.  A multi-instance
deployment must replace it with a shared store.
"""

from __future__ import annotations

import threading
import time
from collections import deque

from app.core.errors import AppError


class FixedWindowLimiter:
    """Limit operations per key inside a fixed time window."""

    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str, *, limit: int, window_seconds: int) -> None:
        """Raise a 429 error when the key exceeds the limit."""

        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._events.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(1, int(window_seconds - (now - bucket[0])) + 1)
                raise AppError(
                    429,
                    "rate_limited",
                    "Too many requests. Wait and try again.",
                    headers={"Retry-After": str(retry_after)},
                )
            bucket.append(now)
            if len(self._events) > 5000:
                self._prune(cutoff)

    def _prune(self, cutoff: float) -> None:
        """Remove empty or expired buckets.  The caller holds the lock."""

        stale = [key for key, bucket in self._events.items() if not bucket or bucket[-1] <= cutoff]
        for key in stale:
            self._events.pop(key, None)

    def reset(self) -> None:
        """Clear all recorded events.  Tests use this helper."""

        with self._lock:
            self._events.clear()


limiter = FixedWindowLimiter()
