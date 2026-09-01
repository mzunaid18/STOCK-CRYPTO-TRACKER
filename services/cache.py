"""A minimal thread-safe, in-process TTL cache.

External market-data APIs are rate limited and slow. Since this app has a
single small SQLite-backed watchlist and no need for a distributed cache,
a simple dict-based store with expiry timestamps is the right amount of
engineering — reach for Redis only if this ever needs to scale beyond one
process.
"""

import threading
import time


class TTLCache:
    def __init__(self):
        self._store = {}
        self._lock = threading.Lock()

    def get(self, key):
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            value, expires_at = entry
            if time.time() > expires_at:
                del self._store[key]
                return None
            return value

    def set(self, key, value, ttl_seconds):
        with self._lock:
            self._store[key] = (value, time.time() + ttl_seconds)


cache = TTLCache()
