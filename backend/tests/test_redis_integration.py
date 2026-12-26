"""Real Redis integration tests - requires running Redis server on localhost:6379."""

import os
import time
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

os.environ.setdefault("ENVIRONMENT", "testing")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("COOKIE_SECURE", "false")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")

from app.core.config import load_settings
import app.core.config as cfg

cfg.settings = load_settings()

from app.core.rate_limiter import (
    RedisRateLimiter,
    RateLimitUnavailableError,
    build_rate_limiter,
)


@pytest.fixture(autouse=True)
def flush_redis():
    import redis as redis_lib

    r = redis_lib.from_url("redis://localhost:6379/0")
    r.flushall()
    yield
    r.flushall()


def test_redis_connection():
    import redis as redis_lib

    r = redis_lib.from_url("redis://localhost:6379/0")
    assert r.ping() is True


def test_redis_lua_script_allowed():
    limiter = RedisRateLimiter("redis://localhost:6379/0")
    assert limiter.check("test:key1", 5, 300) is True


def test_redis_429_after_limit():
    limiter = RedisRateLimiter("redis://localhost:6379/0")
    for _ in range(5):
        assert limiter.check("test:key2", 5, 300) is True
    assert limiter.check("test:key2", 5, 300) is False


def test_redis_window_expiry():
    limiter = RedisRateLimiter("redis://localhost:6379/0")
    for _ in range(5):
        limiter.check("test:key3", 5, 2)
    assert limiter.check("test:key3", 5, 2) is False
    time.sleep(2.1)
    assert limiter.check("test:key3", 5, 2) is True


def test_redis_reset_after_expiry():
    limiter = RedisRateLimiter("redis://localhost:6379/0")
    for _ in range(5):
        limiter.check("test:key4", 5, 2)
    assert limiter.check("test:key4", 5, 2) is False
    time.sleep(2.1)
    assert limiter.check("test:key4", 5, 2) is True


def test_redis_concurrent_requests():
    limiter = RedisRateLimiter("redis://localhost:6379/0")
    results = []

    def worker():
        for _ in range(10):
            results.append(limiter.check("test:key5", 5, 300))

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sum(1 for r in results if r) == 5


def test_redis_shared_state_across_instances():
    a = RedisRateLimiter("redis://localhost:6379/0")
    b = RedisRateLimiter("redis://localhost:6379/0")
    for _ in range(5):
        a.check("test:key6", 5, 300)
    assert b.check("test:key6", 5, 300) is False


def test_redis_connection_failure():
    # Use a non-existent Redis URL
    limiter = RedisRateLimiter("redis://localhost:9999/0", socket_connect_timeout=1.0)
    with pytest.raises(RateLimitUnavailableError):
        limiter.check("test:key7", 5, 300)


def test_redis_production_fail_safe():
    # In production without Redis, must raise, not fall back
    os.environ["ENVIRONMENT"] = "production"
    os.environ.pop("REDIS_URL", None)
    cfg.settings = load_settings()
    with pytest.raises(RateLimitUnavailableError):
        build_rate_limiter()
    # Restore
    os.environ["ENVIRONMENT"] = "testing"
    os.environ["REDIS_URL"] = "redis://localhost:6379/0"
    cfg.settings = load_settings()


def test_redis_reset_behavior():
    limiter = RedisRateLimiter("redis://localhost:6379/0")
    for _ in range(5):
        limiter.check("test:key8", 5, 300)
    assert limiter.check("test:key8", 5, 300) is False
    limiter.reset("test:key8")
    assert limiter.check("test:key8", 5, 300) is True


def test_redis_two_processes_share_state():
    """Simulate two independent backend processes by creating two separate limiter instances."""
    import redis as redis_lib

    r = redis_lib.from_url("redis://localhost:6379/0")
    r.flushall()

    a = RedisRateLimiter("redis://localhost:6379/0")
    b = RedisRateLimiter("redis://localhost:6379/0")

    # Process A makes 3 attempts
    for _ in range(3):
        a.check("test:shared", 5, 300)

    # Process B makes 3 attempts (total 6, exceeds limit of 5)
    for _ in range(3):
        b.check("test:shared", 5, 300)

    # The 6th attempt (from either) should be rate limited
    assert a.check("test:shared", 5, 300) is False
    assert b.check("test:shared", 5, 300) is False
