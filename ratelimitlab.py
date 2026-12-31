"""Three rate limiters, measured on the same traffic.

Every limiter answers one question: allow this request now, or reject it?
They answer it differently, and the difference shows at the edge of a
window, not in the middle.

Limit used throughout: 10 requests per second.

    FixedWindow    counts requests in wall-clock seconds and resets the count
                   when the second changes. Simple, and it leaks: a client
                   that waits for the boundary can send a full window at the
                   end of one second and another at the start of the next.

    SlidingLog     keeps the timestamp of every allowed request and rejects
                   when the count inside the trailing second is already full.
                   Exact, and its memory grows with the rate.

    TokenBucket    holds up to `capacity` tokens and refills at `rate` per
                   second. Allows a burst up to the capacity, then settles at
                   the refill rate.

All three take an explicit timestamp, so the whole measurement is
reproducible: no wall clock, no threads, no sleeps.
"""

from collections import deque


class FixedWindow:
    def __init__(self, limit=10, window=1.0):
        self.limit = limit
        self.window = window
        self._bucket = None
        self._count = 0

    def allow(self, ts):
        bucket = int(ts // self.window)
        if bucket != self._bucket:
            self._bucket = bucket
            self._count = 0
        if self._count < self.limit:
            self._count += 1
            return True
        return False

    def memory(self):
        return 1


class SlidingLog:
    def __init__(self, limit=10, window=1.0):
        self.limit = limit
        self.window = window
        self._hits = deque()

    def allow(self, ts):
        edge = ts - self.window
        # The tolerance matters: traffic arriving exactly at the limit lands on
        # the boundary, and without it float drift rejects the last request of
        # an otherwise legal second.
        while self._hits and self._hits[0] <= edge + 1e-9:
            self._hits.popleft()
        if len(self._hits) < self.limit:
            self._hits.append(ts)
            return True
        return False

    def memory(self):
        return len(self._hits)


class TokenBucket:
    def __init__(self, rate=10.0, capacity=None):
        self.rate = rate
        self.capacity = rate if capacity is None else capacity
        self._tokens = self.capacity
        self._last = None

    def allow(self, ts):
        if self._last is None:
            self._last = ts
        else:
            self._tokens = min(self.capacity, self._tokens + (ts - self._last) * self.rate)
            self._last = ts
        if self._tokens >= 1.0:
            self._tokens -= 1.0
            return True
        return False

    def memory(self):
        return 1


def run(limiter, timestamps):
    """Feed timestamps through a limiter. Returns (allowed, rejected)."""
    allowed = rejected = 0
    for ts in timestamps:
        if limiter.allow(ts):
            allowed += 1
        else:
            rejected += 1
    return allowed, rejected


def allowed_timestamps(limiter, timestamps):
    kept = []
    for ts in timestamps:
        if limiter.allow(ts):
            kept.append(ts)
    return kept


def worst_window(timestamps, window=1.0):
    """Largest number of allowed timestamps inside any trailing window."""
    hits = sorted(timestamps)
    best = 0
    start = 0
    for end, ts in enumerate(hits):
        while hits[start] <= ts - window:
            start += 1
        best = max(best, end - start + 1)
    return best
