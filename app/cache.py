import hashlib
import time
from typing import Dict, Optional, Tuple
from threading import Lock
from .config import settings


class LRUCache:
    """Thread-safe LRU cache with TTL for LLM responses.

    Reduces latency for identical requests by serving cached responses.
    Uses MD5 hash of the prompt as key with configurable TTL.
    """

    def __init__(self, capacity: int = 128, ttl: int = None):
        self.capacity = capacity
        self.ttl = ttl or settings.cache_ttl_seconds
        self._cache: Dict[str, Tuple[float, str]] = {}
        self._lock = Lock()

    def _key(self, system: str, user: str, model: str) -> str:
        raw = f"{system}||{user}||{model}"
        return hashlib.md5(raw.encode()).hexdigest()

    def get(self, system: str, user: str, model: str) -> Optional[str]:
        key = self._key(system, user, model)
        with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return None
            ts, value = entry
            if time.time() - ts > self.ttl:
                del self._cache[key]
                return None
            return value

    def set(self, system: str, user: str, model: str, value: str):
        key = self._key(system, user, model)
        with self._lock:
            if len(self._cache) >= self.capacity:
                oldest = min(self._cache.items(), key=lambda x: x[1][0])
                del self._cache[oldest[0]]
            self._cache[key] = (time.time(), value)

    def clear(self):
        with self._lock:
            self._cache.clear()

    @property
    def size(self) -> int:
        with self._lock:
            return len(self._cache)
