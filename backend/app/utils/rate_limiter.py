"""Thread-safe in-memory sliding-window rate limiter."""

from collections import deque
import math
from threading import Lock
import time
from typing import Deque, Dict, Tuple


class SlidingWindowRateLimiter:
    """Limits requests per key over a rolling time window."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self._max_requests = max(1, max_requests)
        self._window_seconds = max(1, window_seconds)
        self._requests: Dict[str, Deque[float]] = {}
        self._lock = Lock()

    def check(self, key: str) -> Tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - self._window_seconds

        with self._lock:
            self._prune_stale_keys(cutoff)
            timestamps = self._requests.setdefault(key, deque())
            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()

            if len(timestamps) >= self._max_requests:
                retry_after = max(
                    1,
                    math.ceil(timestamps[0] + self._window_seconds - now),
                )
                return False, retry_after

            timestamps.append(now)
            return True, 0

    def _prune_stale_keys(self, cutoff: float) -> None:
        if len(self._requests) < 1024:
            return
        stale_keys = [
            key
            for key, timestamps in self._requests.items()
            if not timestamps or timestamps[-1] <= cutoff
        ]
        for key in stale_keys:
            del self._requests[key]
