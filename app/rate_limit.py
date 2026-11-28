from collections import defaultdict, deque
from threading import Lock
from time import monotonic


class RateLimitExceeded(RuntimeError):
    pass


class RateLimiter:
    def __init__(self, limit: int = 30, window_seconds: float = 60.0) -> None:
        self._limit = limit
        self._window = window_seconds
        self._requests: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str) -> None:
        now = monotonic()
        with self._lock:
            if len(self._requests) > 4096:
                self._requests = defaultdict(
                    deque,
                    {
                        item_key: timestamps
                        for item_key, timestamps in self._requests.items()
                        if timestamps and now - timestamps[-1] < self._window
                    },
                )
            timestamps = self._requests[key]
            while timestamps and now - timestamps[0] >= self._window:
                timestamps.popleft()
            if len(timestamps) >= self._limit:
                raise RateLimitExceeded
            timestamps.append(now)


RATE_LIMITER = RateLimiter()
