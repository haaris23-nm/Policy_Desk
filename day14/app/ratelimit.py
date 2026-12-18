"""Thread-safe token-bucket rate limiter with bounded key memory."""

import math
import threading
import time
from collections.abc import Callable


class RateLimiter:
    """Allow up to per_minute requests per key using a refilling token bucket."""

    def __init__(self, per_minute: int, clock: Callable[[], float] = time.monotonic):
        self.capacity = max(1, per_minute)
        self.refill_per_second = self.capacity / 60.0
        self.clock = clock
        self._buckets: dict[str, tuple[float, float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> int:
        """Return 0 when allowed, or the whole seconds to wait before retrying."""
        with self._lock:
            now = self.clock()
            if len(self._buckets) > 10_000:
                # Drop idle keys so memory stays bounded under high-cardinality traffic.
                self._buckets = {
                    k: v for k, v in self._buckets.items() if now - v[1] < 60
                }
            tokens, last = self._buckets.get(key, (float(self.capacity), now))
            tokens = min(
                float(self.capacity), tokens + (now - last) * self.refill_per_second
            )
            if tokens >= 1:
                self._buckets[key] = (tokens - 1, now)
                return 0
            self._buckets[key] = (tokens, now)
            return math.ceil((1 - tokens) / self.refill_per_second)
