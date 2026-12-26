"""Tests for the rate-limiting abstraction (in-memory and Redis-backed)."""

import os
import time
import threading
from unittest.mock import MagicMock, patch

import pytest

from app.core import rate_limiter as rl
from app.core.rate_limiter import (
    InMemoryRateLimiter,
    RedisRateLimiter,
    RateLimitUnavailableError,
    build_rate_limiter,
    set_rate_limiter,
    reset_rate_limiter,
)


# ---------- In-memory backend ----------


def test_inmemory_allowed_attempts():
    limiter = InMemoryRateLimiter()
    assert limiter.check("ip1", 5, 300) is True
    assert limiter.check("ip1", 5, 300) is True


def test_inmemory_limit_exceeded():
    limiter = InMemoryRateLimiter()
    for _ in range(5):
        assert limiter.check("ip2", 5, 300) is True
    assert limiter.check("ip2", 5, 300) is False


def test_inmemory_window_expiration(monkeypatch):
    limiter = InMemoryRateLimiter()
    base = time.time()
    monkeypatch.setattr(time, "time", lambda: base)
    for _ in range(5):
        limiter.check("ip3", 5, 10)
    # move past window
    monkeypatch.setattr(time, "time", lambda: base + 11)
    assert limiter.check("ip3", 5, 10) is True


def test_inmemory_reset_behavior():
    limiter = InMemoryRateLimiter()
    for _ in range(5):
        limiter.check("ip4", 5, 300)
    assert limiter.check("ip4", 5, 300) is False
    limiter.reset("ip4")
    assert limiter.check("ip4", 5, 300) is True


def test_inmemory_concurrent_attempts():
    limiter = InMemoryRateLimiter()
    results = []

    def worker():
        for _ in range(10):
            results.append(limiter.check("ip5", 5, 300))

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    # Exactly 5 allowed out of 40
    assert sum(1 for r in results if r) == 5


def test_inmemory_shared_state_across_instances():
    # In-memory is per-instance; two instances do NOT share state.
    # This documents the limitation that motivates Redis.
    a = InMemoryRateLimiter()
    b = InMemoryRateLimiter()
    for _ in range(5):
        a.check("ip6", 5, 300)
    # b has no knowledge of a's attempts
    assert b.check("ip6", 5, 300) is True


# ---------- Redis backend (mocked) ----------


def _mock_redis_client():
    client = MagicMock()
    client.ping.return_value = True
    counters = {}

    def _run(keys=None, args=None):
        key = keys[0] if keys else "k"
        counters[key] = counters.get(key, 0) + 1
        limit = int(args[0])
        return 1 if counters[key] <= limit else 0

    script = MagicMock(side_effect=_run)
    client.register_script.return_value = script

    def _delete(key):
        counters.pop(key, None)

    client.delete.side_effect = _delete
    client._counters = counters
    return client


def test_redis_allowed_attempts():
    with patch("redis.from_url") as from_url:
        client = _mock_redis_client()
        from_url.return_value = client
        limiter = RedisRateLimiter("redis://localhost:6379/0")
        for _ in range(5):
            assert limiter.check("ipr1", 5, 300) is True


def test_redis_limit_exceeded():
    with patch("redis.from_url") as from_url:
        client = _mock_redis_client()
        from_url.return_value = client
        limiter = RedisRateLimiter("redis://localhost:6379/0")
        for _ in range(5):
            limiter.check("ipr2", 5, 300)
        assert limiter.check("ipr2", 5, 300) is False


def test_redis_window_expiration():
    # Simulate script returning 1 after window reset by resetting counter via reset()
    with patch("redis.from_url") as from_url:
        client = _mock_redis_client()
        from_url.return_value = client
        limiter = RedisRateLimiter("redis://localhost:6379/0")
        for _ in range(5):
            limiter.check("ipr3", 5, 300)
        assert limiter.check("ipr3", 5, 300) is False
        limiter.reset("ipr3")
        assert limiter.check("ipr3", 5, 300) is True


def test_redis_reset_behavior():
    with patch("redis.from_url") as from_url:
        client = _mock_redis_client()
        from_url.return_value = client
        limiter = RedisRateLimiter("redis://localhost:6379/0")
        for _ in range(5):
            limiter.check("ipr4", 5, 300)
        assert limiter.check("ipr4", 5, 300) is False
        limiter.reset("ipr4")
        client.delete.assert_called_with("ipr4")
        assert limiter.check("ipr4", 5, 300) is True


def test_redis_shared_state_across_instances():
    # Two RedisRateLimiter instances sharing the same mocked client share state.
    with patch("redis.from_url") as from_url:
        client = _mock_redis_client()
        from_url.return_value = client
        a = RedisRateLimiter("redis://localhost:6379/0")
        b = RedisRateLimiter("redis://localhost:6379/0")
        for _ in range(5):
            a.check("ipr5", 5, 300)
        # b uses the same underlying counter (shared client mock)
        assert b.check("ipr5", 5, 300) is False


def test_redis_unavailable_raises():
    with patch("redis.from_url") as from_url:
        client = MagicMock()
        client.ping.return_value = True
        script = MagicMock()
        script.side_effect = Exception("connection refused")
        client.register_script.return_value = script
        from_url.return_value = client
        limiter = RedisRateLimiter("redis://localhost:6379/0")
        with pytest.raises(RateLimitUnavailableError):
            limiter.check("ipr6", 5, 300)


def test_redis_reset_unavailable_raises():
    with patch("redis.from_url") as from_url:
        client = MagicMock()
        client.ping.return_value = True
        client.delete.side_effect = Exception("connection refused")
        client.register_script.return_value = MagicMock()
        from_url.return_value = client
        limiter = RedisRateLimiter("redis://localhost:6379/0")
        with pytest.raises(RateLimitUnavailableError):
            limiter.reset("ipr7")


# ---------- build_rate_limiter / fail-safe ----------


def test_build_rate_limiter_no_redis_dev(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    # reload settings
    from app.core.config import load_settings
    import app.core.config as cfg

    cfg.settings = load_settings()
    monkeypatch.delenv("REDIS_URL", raising=False)
    cfg.settings = load_settings()
    rl.reset_rate_limiter()
    limiter = build_rate_limiter()
    assert isinstance(limiter, InMemoryRateLimiter)


def test_build_rate_limiter_production_requires_redis(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("REDIS_URL", raising=False)
    from app.core.config import load_settings
    import app.core.config as cfg

    cfg.settings = load_settings()
    rl.reset_rate_limiter()
    with pytest.raises(RateLimitUnavailableError):
        build_rate_limiter()


def test_build_rate_limiter_production_redis_unavailable(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    from app.core.config import load_settings
    import app.core.config as cfg

    cfg.settings = load_settings()
    with patch("redis.from_url") as from_url:
        client = MagicMock()
        client.ping.return_value = False
        from_url.return_value = client
        rl.reset_rate_limiter()
        with pytest.raises(RateLimitUnavailableError):
            build_rate_limiter()


def test_production_fail_safe_no_silent_fallback(monkeypatch):
    # In production, an unavailable Redis must NOT silently yield an in-memory limiter.
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    from app.core.config import load_settings
    import app.core.config as cfg

    cfg.settings = load_settings()
    with patch("redis.from_url") as from_url:
        client = MagicMock()
        client.ping.side_effect = Exception("down")
        from_url.return_value = client
        rl.reset_rate_limiter()
        try:
            build_rate_limiter()
            raised = False
        except RateLimitUnavailableError:
            raised = True
        assert raised is True


# ---------- Integration with auth endpoint ----------


def test_auth_rate_limit_uses_limiter(client, monkeypatch):
    # Swap in a fresh in-memory limiter and verify 429 after 5 attempts.
    fresh = InMemoryRateLimiter()
    set_rate_limiter(fresh)
    try:
        for _ in range(5):
            client.post(
                "/api/v1/auth/login",
                json={"email": "nope@test.com", "password": "wrongpassword"},
            )
        r = client.post(
            "/api/v1/auth/login",
            json={"email": "nope@test.com", "password": "wrongpassword"},
        )
        assert r.status_code == 429
    finally:
        reset_rate_limiter()


def test_auth_rate_limit_redis_unavailable_returns_503(client, monkeypatch):
    class BrokenLimiter(rl.RateLimiter):
        def check(self, key, limit, window_seconds):
            raise RateLimitUnavailableError("down")

        def reset(self, key):
            pass

    set_rate_limiter(BrokenLimiter())
    try:
        r = client.post(
            "/api/v1/auth/login",
            json={"email": "x@test.com", "password": "wrongpassword"},
        )
        assert r.status_code == 503
    finally:
        reset_rate_limiter()
