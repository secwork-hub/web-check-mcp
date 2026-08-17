"""MCP Server for Lissy93 Web Check — OSINT website recon for agents.

Wraps WebCheckClient in Model Context Protocol tools.
Zero third-party deps (Python stdlib only).

Modes:
  python -m src.server --stdio      # JSON-RPC over stdin/stdout (dual-mode)
  python -m src.server --manifest   # print tool manifest
  python -m src.server --cli ...    # CLI (see argparse)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import threading
from typing import Any
from urllib.parse import urlparse

from . import __version__
from .client import (
    CHECK_GROUPS,
    CHECKS,
    DEFAULT_BASE_URL,
    DEFAULT_MAX_CHARS,
    DEFAULT_MAX_WORKERS,
    DEFAULT_TIMEOUT,
    WebCheckClient,
)


def _validate_url(url: str) -> str:
    """Validate and normalize URL. Raises ValueError on invalid input."""
    if not url or not isinstance(url, str):
        raise ValueError("URL must be a non-empty string")

    url = url.strip()
    if not url:
        raise ValueError("URL cannot be empty")

    # Add https:// if missing
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    # Basic URL validation
    try:
        parsed = urlparse(url)
        if not parsed.netloc:
            raise ValueError(f"Invalid URL format: {url}")
        # Check for valid domain/IP
        if not re.match(r"^[a-zA-Z0-9.-]+$", parsed.netloc.split(":")[0]):
            raise ValueError(f"Invalid domain format: {parsed.netloc}")
    except Exception as e:
        raise ValueError(f"Invalid URL: {url} - {e!s}")

    return url


def _validate_check_name(name: str) -> str:
    """Validate check name against CHECKS dict."""
    if not name or not isinstance(name, str):
        raise ValueError("Check name must be a non-empty string")

    name = name.strip().lstrip("/")
    if name not in CHECKS:
        raise ValueError(f"Unknown check '{name}'. Use list_checks() to see available checks.")

    return name


def _validate_group_name(group: str) -> str:
    """Validate group name against CHECK_GROUPS dict."""
    if not group or not isinstance(group, str):
        raise ValueError("Group name must be a non-empty string")

    group = group.strip()
    if group not in CHECK_GROUPS:
        raise ValueError(f"Unknown group '{group}'. Known: {', '.join(sorted(CHECK_GROUPS.keys()))}")

    return group


def _validate_positive_int(value: Any, name: str, min_val: int = 1, max_val: int = 1000) -> int:
    """Validate positive integer within range."""
    try:
        val = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a valid integer")
    if val < min_val or val > max_val:
        raise ValueError(f"{name} must be between {min_val} and {max_val}, got {val}")
    return val


_READ_OPEN = {
    "readOnlyHint": True,
    "openWorldHint": True,
    "destructiveHint": False,
}


def _tool(
    name: str,
    description: str,
    properties: dict[str, Any],
    required: list[str] | None = None,
) -> dict[str, Any]:
    schema: dict[str, Any] = {
        "type": "object",
        "properties": properties,
    }
    if required:
        schema["required"] = required
    return {
        "name": name,
        "description": description,
        "inputSchema": schema,
        "annotations": dict(_READ_OPEN),
    }


_URL_PROP = {"type": "string", "description": "Target URL or domain (https:// added if missing)"}
_BASE_PROP = {
    "type": "string",
    "description": f"Web Check API base (default env WEB_CHECK_BASE_URL or {DEFAULT_BASE_URL})",
}
_TIMEOUT_PROP = {"type": "integer", "description": "Per-request timeout seconds", "default": DEFAULT_TIMEOUT}
_MAX_CHARS_PROP = {
    "type": "integer",
    "description": "Truncate each check payload to this many JSON chars (500-1000000)",
    "default": DEFAULT_MAX_CHARS,
    "minimum": 500,
    "maximum": 1_000_000,
}

TOOL_DEFS: list[dict[str, Any]] = [
    _tool(
        "webcheck_list_checks",
        "List available Web Check endpoints/groups (ssl, dns, headers, ports, …).",
        {
            "group": {
                "type": "string",
                "description": "Optional preset: quick|security|server|quality|heavy|redops-seed|all",
            }
        },
        required=[],
    ),
    _tool(
        "webcheck_health",
        "Probe whether the configured Web Check API base URL is reachable. "
        "If recent calls hit 429/403/503, circuit breakers may be open for up to 60s; "
        "check the `circuit_breakers` field before concluding the API is down.",
        {"base_url": _BASE_PROP, "timeout": _TIMEOUT_PROP},
        required=[],
    ),
    _tool(
        "webcheck_run",
        "Run one or more Web Check jobs against a URL (parallel fan-out). "
        "Prefer group=quick for recon; avoid heavy (screenshot/ports/traceroute) unless needed.",
        {
            "url": _URL_PROP,
            "checks": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Explicit check names (e.g. ssl, dns, headers). Overrides group.",
            },
            "group": {
                "type": "string",
                "description": "Preset group if checks omitted: quick|security|server|quality|heavy|redops-seed|all",
                "default": "quick",
            },
            "base_url": _BASE_PROP,
            "timeout": _TIMEOUT_PROP,
            "max_workers": {"type": "integer", "default": 6},
            "max_chars": _MAX_CHARS_PROP,
        },
        required=["url"],
    ),
    _tool(
        "webcheck_run_many",
        "Run the same checks across multiple hosts (sequential hosts, shared rate limiter/cache). "
        "Runs under a wallclock budget (budget_seconds); when it runs out, returns a partial "
        "per-host rollup plus `remaining` hosts for a follow-up call. Detailed results stay in "
        "the cache for follow-up webcheck_run calls.",
        {
            "urls": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Target URLs/domains (max 50, duplicates deduped)",
            },
            "checks": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Explicit check names. Overrides group.",
            },
            "group": {
                "type": "string",
                "description": "Preset group if checks omitted: quick|security|server|quality|heavy|redops-seed|all",
                "default": "quick",
            },
            "base_url": _BASE_PROP,
            "timeout": _TIMEOUT_PROP,
            "max_workers": {"type": "integer", "default": 6},
            "max_chars": _MAX_CHARS_PROP,
            "budget_seconds": {
                "type": "integer",
                "description": "Wallclock budget for the whole batch (10-600)",
                "default": 60,
            },
        },
        required=["urls"],
    ),
    _tool(
        "webcheck_diff",
        "Compare fresh check results for a URL against the last cached snapshot "
        "(requires WEB_CHECK_CACHE_DIR disk cache). Reports added/removed/changed keys per check.",
        {
            "url": _URL_PROP,
            "checks": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Explicit check names. Overrides group.",
            },
            "group": {
                "type": "string",
                "description": "Preset group if checks omitted: quick|security|server|quality|heavy|redops-seed|all",
                "default": "quick",
            },
            "base_url": _BASE_PROP,
            "timeout": _TIMEOUT_PROP,
            "max_workers": {"type": "integer", "default": 6},
            "max_chars": _MAX_CHARS_PROP,
        },
        required=["url"],
    ),
    _tool(
        "webcheck_ssl",
        "Fetch SSL certificate chain for a URL via Web Check /ssl.",
        {"url": _URL_PROP, "base_url": _BASE_PROP, "timeout": _TIMEOUT_PROP, "max_chars": _MAX_CHARS_PROP},
        required=["url"],
    ),
    _tool(
        "webcheck_dns",
        "Fetch DNS records for a domain via Web Check /dns.",
        {"url": _URL_PROP, "base_url": _BASE_PROP, "timeout": _TIMEOUT_PROP, "max_chars": _MAX_CHARS_PROP},
        required=["url"],
    ),
    _tool(
        "webcheck_security",
        "Security bundle: ssl, tls, hsts, http-security, firewall, dnssec, security-txt, threats, block-lists.",
        {
            "url": _URL_PROP,
            "base_url": _BASE_PROP,
            "timeout": _TIMEOUT_PROP,
            "max_workers": {"type": "integer", "default": 6},
            "max_chars": _MAX_CHARS_PROP,
        },
        required=["url"],
    ),
    _tool(
        "webcheck_headers",
        "Fetch HTTP response headers via Web Check /headers.",
        {"url": _URL_PROP, "base_url": _BASE_PROP, "timeout": _TIMEOUT_PROP, "max_chars": _MAX_CHARS_PROP},
        required=["url"],
    ),
    _tool(
        "webcheck_whois",
        "WHOIS / domain registration data via Web Check /whois.",
        {"url": _URL_PROP, "base_url": _BASE_PROP, "timeout": _TIMEOUT_PROP, "max_chars": _MAX_CHARS_PROP},
        required=["url"],
    ),
]


class WebCheckMCPServer:
    """MCP server exposing Web Check as agent tools."""

    def __init__(
        self,
        name: str = "web-check-mcp",
        version: str = __version__,
        default_base_url: str | None = None,
        # Kept for test-injection compatibility (used by TestMCPServer).
        opener: Any = None,
        fallback: bool | None = None,
        base_url: str | None = None,  # backward-compat alias
    ):
        self.name = name
        self.version = version
        # Accept both default_base_url and legacy base_url kwarg
        resolved = default_base_url or base_url
        self.default_base_url = resolved or os.environ.get("WEB_CHECK_BASE_URL", DEFAULT_BASE_URL)
        self._opener = opener
        self._fallback = fallback
        # Shared client: cache / circuit breakers / rate limiter / sticky base
        # must persist across tool calls or they never engage in MCP mode.
        self._shared_client: WebCheckClient | None = None
        self._client_lock = threading.Lock()

    def tools(self) -> list[dict]:
        """Alias for list_tools() used by tests."""
        return self.list_tools()

    def list_tools(self) -> list[dict]:
        return TOOL_DEFS

    def manifest(self) -> dict:
        return {
            "server": {"name": self.name, "version": self.version},
            "capabilities": {"tools": {"listChanged": True}, "resources": {}, "prompts": {}},
            "tools": self.list_tools(),
            "config": {
                "default_base_url": self.default_base_url,
                "check_count": len(CHECKS),
                "groups": sorted(CHECK_GROUPS.keys()),
            },
        }

    _OVERRIDES = ("base_url", "timeout", "max_workers", "max_chars")

    def _client(self, args: dict[str, Any]) -> WebCheckClient:
        """Shared client at default params; ephemeral one on per-call overrides.

        Ephemeral clients share the shared client's rate limiter, cache and
        circuit breakers so per-call overrides can't bypass the throttle.
        """
        with self._client_lock:
            if self._shared_client is None:
                self._shared_client = WebCheckClient(
                    base_url=self.default_base_url,
                    opener=self._opener,
                    fallback=self._fallback,
                )
            shared = self._shared_client
        if not any(args.get(k) for k in self._OVERRIDES):
            return shared
        return WebCheckClient(
            base_url=args.get("base_url") or self.default_base_url,
            timeout=int(args.get("timeout") or DEFAULT_TIMEOUT),
            max_workers=int(args.get("max_workers") or DEFAULT_MAX_WORKERS),
            max_chars=int(args.get("max_chars") or DEFAULT_MAX_CHARS),
            opener=self._opener,
            fallback=self._fallback,
            rate_limiter=shared._rate_limiter,
            cache=shared._cache,
            circuit_breakers=shared._circuit_breakers,
        )

    def handle_tool_call(self, name: str, args: dict[str, Any]) -> str:
        """Alias kept for backward-compat; delegates to call_tool."""
        return "\n".join(
            item.get("text", "") if isinstance(item, dict) else str(item) for item in self.call_tool(name, args)
        )

    def call_tool(self, name: str, args: dict[str, Any]) -> list[dict[str, Any]]:
        args = args or {}

        # Input validation
        try:
            if name == "webcheck_list_checks" and args.get("group"):
                _validate_group_name(args["group"])
            elif name == "webcheck_run_many":
                urls = args.get("urls")
                if not isinstance(urls, list) or not urls:
                    raise ValueError("urls must be a non-empty array")
                if len(urls) > 50:
                    raise ValueError("urls supports at most 50 hosts per call")
                for u in urls:
                    _validate_url(u)
                if "timeout" in args:
                    _validate_positive_int(args["timeout"], "timeout", 1, 300)
                if "max_workers" in args:
                    _validate_positive_int(args["max_workers"], "max_workers", 1, 100)
                if "max_chars" in args:
                    _validate_positive_int(args["max_chars"], "max_chars", 500, 1_000_000)
                if "budget_seconds" in args:
                    _validate_positive_int(args["budget_seconds"], "budget_seconds", 10, 600)
            elif name in [
                "webcheck_ssl",
                "webcheck_dns",
                "webcheck_headers",
                "webcheck_whois",
                "webcheck_security",
                "webcheck_run",
                "webcheck_diff",
                "webcheck_health",
            ]:
                if "url" in args:
                    _validate_url(args["url"])
                if "timeout" in args:
                    _validate_positive_int(args["timeout"], "timeout", 1, 300)
                if "max_workers" in args:
                    _validate_positive_int(args["max_workers"], "max_workers", 1, 100)
                if "max_chars" in args:
                    _validate_positive_int(args["max_chars"], "max_chars", 500, 1_000_000)
        except ValueError as e:
            return [{"type": "text", "text": json.dumps({"error": str(e), "tool": name})}]

        try:
            if name == "webcheck_list_checks":
                client = self._client(args)
                group = args.get("group")
                items = client.list_checks(group=group)
                text = json.dumps(
                    {
                        "group": group or "all",
                        "count": len(items),
                        "checks": items,
                        "groups": dict(CHECK_GROUPS),
                    },
                    ensure_ascii=False,
                )
                return [{"type": "text", "text": text}]

            if name == "webcheck_health":
                client = self._client(args)
                return [{"type": "text", "text": json.dumps(client.health(), ensure_ascii=False)}]

            if name == "webcheck_run":
                client = self._client(args)
                result = client.run(
                    url=args["url"],
                    checks=args.get("checks"),
                    group=args.get("group") or ("quick" if not args.get("checks") else None),
                    max_workers=args.get("max_workers"),
                )
                return [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]

            if name == "webcheck_run_many":
                client = self._client(args)
                result = client.run_many(
                    urls=args["urls"],
                    checks=args.get("checks"),
                    group=args.get("group") or ("quick" if not args.get("checks") else None),
                    max_workers=args.get("max_workers"),
                    budget_seconds=int(args.get("budget_seconds") or 60),
                )
                return [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]

            if name == "webcheck_diff":
                client = self._client(args)
                result = client.diff(
                    url=args["url"],
                    checks=args.get("checks"),
                    group=args.get("group") or ("quick" if not args.get("checks") else None),
                    max_workers=args.get("max_workers"),
                )
                return [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]

            if name == "webcheck_ssl":
                client = self._client(args)
                return [{"type": "text", "text": json.dumps(client.check_one("ssl", args["url"]), ensure_ascii=False)}]

            if name == "webcheck_dns":
                client = self._client(args)
                return [{"type": "text", "text": json.dumps(client.check_one("dns", args["url"]), ensure_ascii=False)}]

            if name == "webcheck_security":
                client = self._client(args)
                return [
                    {
                        "type": "text",
                        "text": json.dumps(
                            client.run(url=args["url"], group="security", max_workers=args.get("max_workers")),
                            ensure_ascii=False,
                        ),
                    }
                ]

            if name == "webcheck_headers":
                client = self._client(args)
                return [
                    {"type": "text", "text": json.dumps(client.check_one("headers", args["url"]), ensure_ascii=False)}
                ]

            if name == "webcheck_whois":
                client = self._client(args)
                return [
                    {"type": "text", "text": json.dumps(client.check_one("whois", args["url"]), ensure_ascii=False)}
                ]

            return [{"type": "text", "text": json.dumps({"error": f"Unknown tool: {name}"})}]
        except KeyError as e:
            return [{"type": "text", "text": json.dumps({"error": f"Missing required parameter: {e}", "tool": name})}]
        except Exception as e:
            return [{"type": "text", "text": json.dumps({"error": str(e), "tool": name})}]


def _run_stdio() -> None:
    """Delegate to the dual-mode stdio transport in src.stdio (WC-010).

    The old NDJSON-only loop that lived here is superseded by
    ``src.stdio.run_stdio`` which auto-detects Content-Length vs NDJSON
    framing per message and has 18 dedicated unit tests.
    """
    from .stdio import run_stdio  # lazy import — keeps server.py self-contained

    run_stdio()


def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="web-check-mcp — agent wrapper for Lissy93 Web Check API")
    parser.add_argument("--stdio", action="store_true", help="STDIO JSON-RPC MCP mode (dual-mode framing)")
    parser.add_argument("--manifest", action="store_true", help="Print MCP manifest JSON")
    parser.add_argument(
        "--base-url",
        default=os.environ.get("WEB_CHECK_BASE_URL", DEFAULT_BASE_URL),
        help="Web Check API base URL",
    )
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    parser.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
    parser.add_argument("--max-workers", type=int, default=6)

    sub = parser.add_subparsers(dest="cmd")

    p_list = sub.add_parser("list", help="List checks")
    p_list.add_argument("--group", default=None)

    sub.add_parser("health", help="Probe API base")

    p_run = sub.add_parser("run", help="Run checks against a URL")
    p_run.add_argument("url")
    p_run.add_argument("--group", default="quick")
    p_run.add_argument("--check", action="append", dest="checks", default=None)

    p_one = sub.add_parser("check", help="Run a single named check")
    p_one.add_argument("check_name")
    p_one.add_argument("url")

    args = parser.parse_args(argv)

    # CLI parity with the MCP validation (kept lax on purpose: direct client
    # users may want tiny caps for debugging, but 0/negative is a bug).
    if args.max_chars < 1:
        parser.error("--max-chars must be a positive integer")

    if args.stdio:
        _run_stdio()
        return 0
    if args.manifest:
        print(json.dumps(WebCheckMCPServer(default_base_url=args.base_url).manifest(), indent=2))
        return 0

    client = WebCheckClient(
        base_url=args.base_url,
        timeout=args.timeout,
        max_workers=args.max_workers,
        max_chars=args.max_chars,
    )

    if args.cmd == "list":
        print(json.dumps(client.list_checks(group=args.group), indent=2))
        return 0
    if args.cmd == "health":
        h = client.health()
        print(json.dumps(h, indent=2))
        return 0 if h.get("reachable") else 2
    if args.cmd == "run":
        out = client.run(url=args.url, checks=args.checks, group=None if args.checks else args.group)
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0 if out.get("ok_count", 0) > 0 else 2
    if args.cmd == "check":
        one = client.check_one(args.check_name, args.url)
        print(json.dumps(one, indent=2, ensure_ascii=False))
        return 0 if one.get("ok") else 2

    parser.print_help()
    return 1


def main(argv: list[str] | None = None) -> None:
    raise SystemExit(_cli(argv))


if __name__ == "__main__":
    main()
