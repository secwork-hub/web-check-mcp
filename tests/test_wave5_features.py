"""Tests for the v0.4.0 wave: shared client, disk cache, diff, batch."""

from __future__ import annotations

import json
import os
import sys
from unittest.mock import patch

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.client import CHECK_GROUPS, DiskCache, WebCheckClient
from src.server import WebCheckMCPServer


class FakeOpener:
    """Mock HTTP opener returning canned JSON bodies in order.

    Mirrors the real opener contract: raw (non-tuple) return is treated as
    (200, body) by the client.
    """

    def __init__(self, bodies=None, status: int = 200):
        self.bodies = bodies or []
        self.status = status
        self.call_count = 0

    def __call__(self, url, timeout=25):
        self.call_count += 1
        if self.call_count <= len(self.bodies):
            body = self.bodies[self.call_count - 1]
            return body if self.status == 200 else (self.status, body)
        # Repeat the last body once bodies are exhausted (deterministic)
        body = self.bodies[-1] if self.bodies else {"ok": True}
        return body if self.status == 200 else (self.status, body)


class TestSharedClient:
    def test_default_params_reuse_one_client(self):
        s = WebCheckMCPServer()
        assert s._client({}) is s._client({})
        assert s._client({"url": "example.com"}) is s._client({})

    def test_overrides_build_ephemeral_clients(self):
        s = WebCheckMCPServer()
        shared = s._client({})
        assert s._client({"base_url": "http://self.host/api"}) is not shared
        assert s._client({"timeout": 10}) is not shared
        assert s._client({"max_workers": 3}) is not shared
        assert s._client({"max_chars": 500}) is not shared

    def test_cache_persists_across_tool_calls(self):
        opener = FakeOpener([{"a": "1"}])
        s = WebCheckMCPServer(opener=opener, fallback=False)

        first = json.loads(s.call_tool("webcheck_dns", {"url": "example.com"})[0]["text"])
        second = json.loads(s.call_tool("webcheck_dns", {"url": "example.com"})[0]["text"])

        assert first["ok"] is True
        assert second.get("cached") is True
        assert opener.call_count == 1
        health = json.loads(s.call_tool("webcheck_health", {})[0]["text"])
        assert health["cache_stats"]["hits"] == 1

    def test_health_timeout_is_validated(self):
        s = WebCheckMCPServer()
        out = json.loads(s.call_tool("webcheck_health", {"timeout": "nope"})[0]["text"])
        assert "error" in out


class TestDiskCache:
    def test_set_get_and_stats(self, tmp_path):
        cache = DiskCache(str(tmp_path), ttl_seconds=300)
        assert cache.get("https://example.com", "dns") is None
        cache.set("https://example.com", "dns", {"ok": True, "data": {"a": 1}})
        assert cache.get("https://example.com", "dns")["data"] == {"a": 1}
        stats = cache.stats()
        assert stats["hits"] == 1 and stats["misses"] == 1
        assert stats["backend"] == "sqlite"

    def test_expiry_and_snapshot_ignore_ttl(self, tmp_path):
        cache = DiskCache(str(tmp_path), ttl_seconds=0)
        # ttl=0 disables get() but snapshots remain for diff baselines
        cache.set("https://example.com", "dns", {"data": {"a": 1}})
        assert cache.get("https://example.com", "dns") is None
        fetched_at, row = cache.snapshot("https://example.com", "dns")
        assert fetched_at > 0 and row["data"] == {"a": 1}

    def test_clear(self, tmp_path):
        cache = DiskCache(str(tmp_path), ttl_seconds=300)
        cache.set("https://example.com", "dns", {"data": 1})
        cache.clear()
        assert cache.stats()["size"] == 0

    def test_client_picks_disk_cache_from_env(self, tmp_path):
        with patch.dict(os.environ, {"WEB_CHECK_CACHE_DIR": str(tmp_path)}):
            client = WebCheckClient(base_url="https://test.com/api", fallback=False)
        assert isinstance(client._cache, DiskCache)


class TestDiff:
    def test_requires_disk_cache(self):
        client = WebCheckClient(base_url="https://test.com/api", opener=FakeOpener(), fallback=False)
        with pytest.raises(TypeError, match="WEB_CHECK_CACHE_DIR"):
            client.diff("example.com", checks=["dns"])

    def test_first_run_has_no_baseline_then_detects_delta(self, tmp_path):
        opener = FakeOpener([{"a": "1"}, {"a": "2", "b": "3"}])
        with patch.dict(os.environ, {"WEB_CHECK_CACHE_DIR": str(tmp_path)}):
            client = WebCheckClient(base_url="https://test.com/api", opener=opener, fallback=False)

        first = client.diff("example.com", checks=["dns"])
        assert first["changes"]["dns"]["status"] == "no_baseline"
        assert first["summary"]["no_baseline"] == 1

        second = client.diff("example.com", checks=["dns"])
        change = second["changes"]["dns"]
        assert change["status"] == "changed"
        assert change["added"] == ["b"]
        assert change["changed"] == ["a"]
        assert change["removed"] == []
        assert second["summary"]["changed"] == 1

    def test_unchanged_payload_reported_unchanged(self, tmp_path):
        opener = FakeOpener([{"a": "1"}])
        with patch.dict(os.environ, {"WEB_CHECK_CACHE_DIR": str(tmp_path)}):
            client = WebCheckClient(base_url="https://test.com/api", opener=opener, fallback=False)
        client.diff("example.com", checks=["dns"])
        out = client.diff("example.com", checks=["dns"])
        assert out["unchanged"] == ["dns"]
        # snapshot baseline must not carry the transient "cached" marker
        _at, row = client._cache.snapshot("https://example.com", "dns", client.max_chars)
        assert "cached" not in row

    def test_mcp_tool_error_without_disk_cache(self):
        s = WebCheckMCPServer(opener=FakeOpener(), fallback=False)
        out = json.loads(s.call_tool("webcheck_diff", {"url": "example.com"})[0]["text"])
        assert "WEB_CHECK_CACHE_DIR" in out["error"]


class TestRunMany:
    def test_rollup_and_dedup(self):
        opener = FakeOpener([{"ok": True}] * 10)
        client = WebCheckClient(base_url="https://test.com/api", opener=opener, fallback=False)
        out = client.run_many(["a.example.com", "https://a.example.com", "b.example.com"], checks=["dns"])
        assert out["urls"] == ["https://a.example.com", "https://b.example.com"]
        assert out["ok_total"] == 2 and out["fail_total"] == 0
        assert out["hosts"]["https://a.example.com"]["ok_count"] == 1

    def test_failed_checks_listed_per_host(self):
        opener = FakeOpener([{"error": "boom"}] * 8, status=500)
        client = WebCheckClient(base_url="https://test.com/api", opener=opener, fallback=False)
        with patch("time.sleep"):
            out = client.run_many(["a.example.com"], checks=["dns"])
        assert out["fail_total"] == 1
        assert out["hosts"]["https://a.example.com"]["failed_checks"] == ["dns"]

    def test_mcp_validation(self):
        s = WebCheckMCPServer()
        out = json.loads(s.call_tool("webcheck_run_many", {"urls": []})[0]["text"])
        assert "non-empty" in out["error"]
        out = json.loads(
            s.call_tool("webcheck_run_many", {"urls": [f"h{i}.example.com" for i in range(51)]})[0]["text"]
        )
        assert "50" in out["error"]

    def test_mcp_rollup(self):
        opener = FakeOpener([{"ok": True}] * 10)
        s = WebCheckMCPServer(opener=opener, fallback=False)
        out = json.loads(
            s.call_tool("webcheck_run_many", {"urls": ["a.example.com", "b.example.com"], "checks": ["dns"]})[0]["text"]
        )
        assert out["ok_total"] == 2


class TestRedopsSeedPreset:
    def test_preset_defined(self):
        assert CHECK_GROUPS["redops-seed"] == [
            "get-ip",
            "dns",
            "tech-stack",
            "ports",
            "headers",
            "ssl",
            "redirects",
        ]

    def test_resolves_via_client(self):
        client = WebCheckClient(base_url="https://test.com/api", fallback=False)
        assert client.resolve_checks(group="redops-seed") == CHECK_GROUPS["redops-seed"]

    def test_listed_in_tool_output(self):
        s = WebCheckMCPServer()
        out = json.loads(s.call_tool("webcheck_list_checks", {"group": "redops-seed"})[0]["text"])
        assert out["count"] == 7
        assert "redops-seed" in out["groups"]
