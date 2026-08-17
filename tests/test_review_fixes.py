"""Regression tests for the v0.4.0 code-review fix round (v0.4.1).

One runnable check per fixed defect: truncate clamp, circuit-breaker
recording, non-retryable rate-limit timeout, env degradation, multibyte
Content-Length framing, run_many wallclock budget, shared override state.
"""

from __future__ import annotations

import io
import json

import pytest

from src.client import (
    RateLimiter,
    RateLimitTimeout,
    ResultCache,
    WebCheckClient,
    truncate_payload,
)
from src.server import WebCheckMCPServer
from src.stdio import iter_messages

_OK_OPENER = lambda url, timeout=25: (200, {"ok": True})


def _client(opener=_OK_OPENER, **kw):
    return WebCheckClient(base_url="http://localhost:3000", opener=opener, fallback=False, **kw)


class TestTruncateClamp:
    def test_dict_small_cap_stays_bounded(self):
        out = json.dumps(truncate_payload({"a": "x" * 2000, "b": "y" * 2000}, max_chars=50))
        assert len(out) < 300  # was 4000+ via negative slice

    def test_str_small_cap_stays_bounded(self):
        out = truncate_payload("z" * 5000, max_chars=10)
        assert len(out) < 100  # was 5002


class TestCircuitBreakerRecordsBlocking:
    def test_consecutive_429_opens_breaker(self):
        c = _client(opener=lambda url, timeout=25: (429, {"e": 1}))
        base = c._candidate_bases()[0]
        for _ in range(5):
            r = c.check_one("ssl", "example.com")
            assert not r["ok"]
        assert c._circuit_breakers[base].state == "open"
        # sixth call fails fast without touching the network
        r = c.check_one("ssl", "example.com")
        assert "circuit breakers open" in r["error"]


class TestRateLimitTimeoutNotRetried:
    def test_starved_limiter_single_opener_call(self):
        c = _client()
        t = [0.0]
        c._rate_limiter = RateLimiter(
            tokens_per_second=0.001,
            bucket_size=1,
            clock=lambda: t[0],
            sleeper=lambda s: t.__setitem__(0, t[0] + s),
        )
        calls = []

        def opener(url, timeout=25):
            calls.append(url)
            return (200, {"ok": True})

        c._opener = opener
        assert c.check_one("ssl", "example.com")["ok"]
        r = c.check_one("dns", "example.com")
        assert r["error"] == "rate limit timeout"
        assert len(calls) == 1  # no retry multiplication, no fallback probe

    def test_exception_type(self):
        assert issubclass(RateLimitTimeout, Exception)


class TestEnvDegradation:
    def test_bad_rate_limit_falls_back_to_default(self, monkeypatch):
        monkeypatch.setenv("WEB_CHECK_RATE_LIMIT", "abc")
        c = WebCheckClient(base_url="http://localhost:3000", opener=_OK_OPENER, fallback=False)
        assert c._rate_limiter.tokens_per_second == 1.0

    def test_unwritable_cache_dir_degrades_to_memory(self, monkeypatch):
        monkeypatch.setenv("WEB_CHECK_CACHE_DIR", "/proc/nonexistent-cache-dir/x")
        monkeypatch.setenv("WEB_CHECK_CACHE_TTL", "not-a-number")
        c = WebCheckClient(base_url="http://localhost:3000", opener=_OK_OPENER, fallback=False)
        assert isinstance(c._cache, ResultCache)
        assert c._cache_init_error and "unusable" in c._cache_init_error


class TestMultibyteContentLength:
    def test_two_framed_messages_both_parse(self):
        body1 = json.dumps({"note": "привет"}, ensure_ascii=False)
        frame1 = f"Content-Length: {len(body1.encode('utf-8'))}\r\n\r\n{body1}"
        frame2 = json.dumps({"x": 1}) + "\n"
        msgs = list(iter_messages(io.StringIO(frame1 + frame2)))
        assert msgs[0][0] == {"note": "привет"}
        assert msgs[0][2] is None
        assert msgs[1][0] == {"x": 1}
        assert msgs[1][2] is None


class TestRunManyBudget:
    def test_zero_budget_returns_first_host_plus_remaining(self):
        c = _client()
        out = c.run_many(["a.com", "b.com", "c.com"], checks=["ssl"], budget_seconds=0)
        assert len(out["hosts"]) == 1
        assert out["remaining"] == ["https://b.com", "https://c.com"]
        assert out["budget_seconds"] == 0

    def test_server_rejects_out_of_range_budget(self):
        srv = WebCheckMCPServer(opener=_OK_OPENER)
        res = srv.call_tool("webcheck_run_many", {"urls": ["a.com"], "budget_seconds": 5})
        assert "between 10 and 600" in json.loads(res[0]["text"])["error"]


class TestSharedOverrideState:
    def test_ephemeral_client_shares_throttle_cache_breakers(self):
        srv = WebCheckMCPServer(opener=_OK_OPENER)
        shared = srv._client({})
        eph = srv._client({"timeout": 5})
        assert eph is not shared
        assert eph.timeout == 5
        assert eph._rate_limiter is shared._rate_limiter
        assert eph._cache is shared._cache
        assert eph._circuit_breakers is shared._circuit_breakers


class TestMaxCharsValidation:
    @pytest.mark.parametrize("tool", ["webcheck_run", "webcheck_run_many"])
    def test_small_max_chars_rejected(self, tool):
        srv = WebCheckMCPServer(opener=_OK_OPENER)
        args = {"max_chars": 10}
        args["url" if tool == "webcheck_run" else "urls"] = "example.com" if tool == "webcheck_run" else ["example.com"]
        res = srv.call_tool(tool, args)
        assert "max_chars must be between" in json.loads(res[0]["text"])["error"]
