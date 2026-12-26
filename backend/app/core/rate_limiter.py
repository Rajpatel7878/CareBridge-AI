"""Reusable rate-limiting abstraction for CareBridge AI.

Supports an in-memory backend (development/testing) and a Redis-backed backend
(production/multi-worker). Production must never silently fall back to the
in-memory backend when Redis is unavailable.
"""

import logging
import time
from abc import ABC, abstractmethod
from collections import defaultdict, deque
from threading import Lock

from app.core import config as _config_mod

logger = logging.getLogger(__name__)

# Lua script executed atomically on Redis to increment a counter and set TTL.
# Returns 1 if allowed, 0 if rate-limited.
_RATE_LIMIT_SCRIPT = """
local key = KEYS[1]
local limit = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local current = redis.call('INCR', key)
if current == 1 then
    redis.call('EXPIRE', key, window)
end
if current > limit then
    return 0
end
return 1
"""


class RateLimitExceeded(Exception):
    """Raised when a rate limit is exceeded."""


class RateLimitUnavailableError(Exception):
    """Raised when the rate-limit backend is unavailable in a fail-safe context."""


class RateLimiter(ABC):
    @abstractmethod
    def check(self, key: str, limit: int, window_seconds: int) -> bool:
        """Return True if the request is allowed, False if rate-limited."""

    @abstractmethod
    def reset(self, key: str) -> None:
        """Reset the counter for a key (used in tests)."""


class InMemoryRateLimiter(RateLimiter):
    def __init__(self):
        self._attempts: dict[str, deque] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, limit: int, window_seconds: int) -> bool:
        now = time.time()
        with self._lock:
            attempts = self._attempts[key]
            while attempts and attempts[0] < now - window_seconds:
                attempts.popleft()
            if len(attempts) >= limit:
                return False
            attempts.append(now)
            return True

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)


class RedisRateLimiter(RateLimiter):
    def __init__(
        self,
        redis_url: str,
        socket_timeout: float = 2.0,
        socket_connect_timeout: float = 2.0,
    ):
        import redis as redis_lib

        self._redis_lib = redis_lib
        self._client = redis_lib.from_url(
            redis_url,
            socket_timeout=socket_timeout,
            socket_connect_timeout=socket_connect_timeout,
            decode_responses=True,
        )
        self._script = self._client.register_script(_RATE_LIMIT_SCRIPT)

    def check(self, key: str, limit: int, window_seconds: int) -> bool:
        try:
            result = self._script(keys=[key], args=[limit, window_seconds])
            return bool(result)
        except Exception as exc:
            logger.error("Redis rate limiter error: %s", exc)
            raise RateLimitUnavailableError("Redis rate limiter unavailable") from exc

    def reset(self, key: str) -> None:
        try:
            self._client.delete(key)
        except Exception as exc:
            logger.error("Redis rate limiter reset error: %s", exc)
            raise RateLimitUnavailableError("Redis rate limiter unavailable") from exc

    def ping(self) -> bool:
        try:
            return bool(self._client.ping())
        except Exception:  # noqa: BLE001
            return False


def build_rate_limiter() -> RateLimiter:
    """Build a rate limiter based on configuration.

    In production, Redis is required; if unavailable, raises so the application
    does not silently fall back to an insecure per-process limiter.
    """
    redis_url = getattr(_config_mod.settings, "redis_url", None)
    if redis_url:
        try:
            limiter = RedisRateLimiter(
                redis_url,
                socket_timeout=getattr(
                    _config_mod.settings, "redis_socket_timeout", 2.0
                ),
                socket_connect_timeout=getattr(
                    _config_mod.settings, "redis_socket_connect_timeout", 2.0
                ),
            )
            if not limiter.ping():
                raise RateLimitUnavailableError("Redis ping failed")
            return limiter
        except RateLimitUnavailableError:
            if _config_mod.settings.environment == "production":
                raise
            logger.warning(
                "Redis unavailable; falling back to in-memory rate limiter (non-production)"
            )
            return InMemoryRateLimiter()
        except Exception as exc:
            if _config_mod.settings.environment == "production":
                raise RateLimitUnavailableError(
                    "Redis unavailable in production"
                ) from exc
            logger.warning(
                "Redis unavailable; falling back to in-memory rate limiter (non-production): %s",
                exc,
            )
            return InMemoryRateLimiter()
    if _config_mod.settings.environment == "production":
        raise RateLimitUnavailableError("REDIS_URL is required in production")
    return InMemoryRateLimiter()


# Module-level singleton, swappable for tests.
_rate_limiter: RateLimiter | None = None


def get_rate_limiter() -> RateLimiter:
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = build_rate_limiter()
    return _rate_limiter


def set_rate_limiter(limiter: RateLimiter | None) -> None:
    global _rate_limiter
    _rate_limiter = limiter


def reset_rate_limiter() -> None:
    global _rate_limiter
    _rate_limiter = None
