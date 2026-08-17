"""Regression tests for the v0.4.1 post-release review-fix round (v0.4.2).

One runnable check per fixed defect: cache key scoped by max_chars,
run_many per-host timeout clamp, truncate list branch at tiny caps,
CLI --max-chars guard.
"""

from __future__ import annotations

import json

import pytest

from src.client import ResultCache, WebCheckClient, truncate_payload
from src.server import _cli

_BIG_PAYLOAD = lambda url, timeout=25: (200, {"blob": "x" * 20000})


def _client(opener=_BIG_PAYLOAD, **kw):
    return WebCheckClient(base_url="http://localhost:3000", opener=opener, fallback=False, **kw)


class TestCacheKeyScopedByMaxChars:
    def test_small_cap_result_not_served_to_large_cap_call(self):
        shared = ResultCache(ttl_seconds=300)
        small = _client(max_chars=500, cache=shared)
        big = _client(max_chars=12000, cache=shared)
        small.check_one("ssl", "https://example.com")  # caches truncated-to-500
        r = big.check_one("ssl", "https://example.com")
        assert not r.get("cached"), "large-cap call must not hit the small-cap entry"
        assert len(json.dumps(r["data"])) > 500
        # Same cap hits its own entry on the second call
        assert big.check_one("ssl", "https://example.com").get("cached")


class TestTruncateListTinyCap:
    def test_list_branch_bounded_at_cap_3(self):
        out = truncate_payload(["q" * 100000], max_chars=3)
        assert len(json.dumps(out, ensure_ascii=False, default=str)) < 500


class TestBudgetClampsPerHostTimeout:
    def test_host_timeout_clamped_to_remaining_budget(self):
        seen: list[int] = []

        def opener(url, timeout=25):
            seen.append(timeout)
            return 200, {"ok": True}

        c = _client(opener=opener, timeout=300)
        c.run_many(["https://a.com", "https://b.com"], group="quick", budget_seconds=10)
        assert seen, "opener never called"
        assert all(t <= 10 for t in seen), f"timeout not clamped to budget: {seen}"
        assert c.timeout == 300, "timeout_override must restore the client timeout"

    def test_run_restores_timeout_on_error(self):
        c = _client(timeout=42)

        def boom(*a, **kw):
            raise RuntimeError("boom")

        c.check_one = boom
        with pytest.raises(RuntimeError, match="boom"):
            c.run("https://example.com", checks=["ssl"], timeout_override=5)
        assert c.timeout == 42


class TestCliMaxCharsGuard:
    def test_non_positive_max_chars_rejected(self):
        with pytest.raises(SystemExit):
            _cli(["--max-chars", "0", "health"])
