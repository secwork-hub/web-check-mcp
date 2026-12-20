![web-check-mcp — Web checks. Agent-ready output.](assets/brand/readme-cover.svg)

# Web Check MCP

<!-- mcp-name: io.github.secwork-hub/web-check-mcp -->

**Web checks. Agent-ready output.**

> Agent wrapper for [Lissy93/web-check](https://github.com/Lissy93/web-check) — 31 OSINT checks as MCP tools + CLI.

[Quick Start](#quick-start) · [MCP config](#mcp-client-config) · [Tool reference](#tool-reference) · [Self-hosting](#self-host-optional)

**Scope:** this wrapper depends on upstream Web Check and target availability;
it is not an independent scanner or a security certification. Use only within
an authorized scope. Public endpoints may rate-limit or challenge requests.

**Checks:** run `python3 -m pytest tests/ -m "not integration"`; see [CONTRIBUTING.md](CONTRIBUTING.md).
Select the offline test suite; do not run live API checks for branding QA.

<details>
<summary>Package and tooling badges</summary>

[![PyPI](https://img.shields.io/pypi/v/web-check-mcp)](https://pypi.org/project/web-check-mcp/)
[![Python](https://img.shields.io/pypi/pyversions/web-check-mcp)](https://pypi.org/project/web-check-mcp/)
[![CI](https://github.com/secwork-hub/web-check-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/secwork-hub/web-check-mcp/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![codecov](https://codecov.io/gh/ameobius-ai/web-check-mcp/branch/main/graph/badge.svg)](https://codecov.io/gh/ameobius-ai/web-check-mcp)
[![Security: bandit](https://img.shields.io/badge/security-bandit-yellow.svg)](https://github.com/PyCQA/bandit)
[![code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Imports: isort](https://img.shields.io/badge/%20imports-isort-%231674b1)](https://pycqa.github.io/isort/)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit)](https://github.com/pre-commit/pre-commit)

</details>

## Project context

Gap verified 2026-07-25: no public MCP/SDK/Hermes skill existed for this API. This package fills it.

## Features

- **10 MCP tools**: `webcheck_run`, `webcheck_run_many`, `webcheck_diff`, `webcheck_ssl`, `webcheck_dns`, `webcheck_security`, `webcheck_headers`, `webcheck_whois`, `webcheck_list_checks`, `webcheck_health`
- **31 OpenAPI checks** from upstream (`ssl`, `dns`, `headers`, `ports`, `firewall`, `whois`, …)
- **Presets**: `quick` | `security` | `server` | `quality` | `heavy` | `redops-seed` | `all`
- **Parallel fan-out** + **payload truncation** (agent-context safe)
- **Shared client state** — cache / circuit breakers / rate limiter persist across tool calls in MCP mode
- **Optional persistent disk cache** (`WEB_CHECK_CACHE_DIR`, sqlite) — snapshots survive restarts and power `webcheck_diff`
- **Zero pip deps** — Python 3.10+ stdlib only
- **STDIO JSON-RPC** with `initialize` handshake + tool annotations (`readOnlyHint` + `openWorldHint`)

## Public API availability and fallback

The wrapper knows these public bases. The response notes below were recorded
previously without an observation date; they were not rechecked for this update
and are not a current availability guarantee.

| Base | Previously recorded response (undated) |
|------|--------|
| `web-check.as93.net/api` (Netlify mirror) | **200 OK** — more open, Cloudflare front |
| `web-check.xyz/api` (Vercel primary) | **200/429** — may challenge datacenter IPs |

`WEB_CHECK_BASE_URL` selects the primary base. Setting it explicitly to a public
`https://web-check.*` URL does **not** disable fallback: fallback auto-enables
when the normalized base starts with `https://web-check.`. In library code,
`WebCheckClient(fallback=False)` restricts candidates to the primary base;
`WebCheckClient(fallback=True)` includes the configured public alternatives.
A self-hosted/local base does not auto-enable public fallback.

Fake-response tests cover failover, disabled fallback, sticky base selection and
challenge responses; they do not establish live endpoint health. These public
examples use no API key or authentication, but requests can still be challenged,
rate-limited or unavailable.

## Self-host (optional)

For heavy load or offline use:

```bash
docker run -d --name web-check -p 3000:3000 lissy93/web-check
export WEB_CHECK_BASE_URL=http://127.0.0.1:3000/api
```

Or compose (upstream + thin MCP image):

```bash
docker compose up -d web-check
# MCP stdio still launched by host; see Dockerfile ENTRYPOINT
```

Upstream Go rewrite [`xray-web/web-check-api`](https://github.com/xray-web/web-check-api) is early WIP — prefer Node/Docker image for full endpoint parity.

## Quick Start

### Install from a checkout

Use **Python 3.10+**. The runtime uses only the standard library; no Web Check
service or API credentials are needed for the offline first run below. These
commands use a POSIX shell:

```bash
git clone https://gitlab.com/ameobius-ai/web-check-mcp.git
cd web-check-mcp
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
```

Installation may fetch the build tooling declared in [pyproject.toml](pyproject.toml);
that download is separate from the offline runtime check. The published-package
alternative is `python3 -m pip install web-check-mcp`, but a published version may
differ from this checkout; see the existing [release-status note](#production-readiness-features-v040).

### First run — local metadata only

With the virtual environment active, copy this whole block. Its subshell clears
wrapper settings **only for this run**, so an inherited cache directory is not
opened and a configured private base URL is not printed:

```bash
(
    set -eu
    unset WEB_CHECK_BASE_URL WEB_CHECK_TIMEOUT WEB_CHECK_MAX_CHARS WEB_CHECK_MAX_WORKERS
    unset WEB_CHECK_CACHE_DIR WEB_CHECK_CACHE_TTL WEB_CHECK_RATE_LIMIT
    web-check-mcp --manifest
    web-check-mcp list --group quick
)
```

Both commands exit `0` and print JSON. Expected selected fields/results for this
checkout:

- Manifest: `server.name` is `web-check-mcp`, `server.version` is `0.4.2`,
  `tools` contains **10 tools**, and `config.check_count` is `31`.
- Quick catalog: **6 records**, named `get-ip`, `status`, `headers`, `dns`, `ssl`
  and `redirects`. Each record describes a check (`name`, `path`, `group`,
  `summary`, `param`); listing `ssl` does **not** run an SSL check.

This validates the installed wrapper and its local catalog, **not** Web Check,
provider or target availability, successful scanning, or security certification.
No request, DNS lookup or listener is needed. With the cache setting unset,
these metadata commands create no cache database or fixture to clean up.
`web-check-mcp --help` is another local next step; for fake-response tests and
static checks, use the existing [offline contribution workflow](CONTRIBUTING.md#running-tests).

### Live API and MCP commands — separate from the first run

The original commands below are a separate operational path: `health`, `run` and
`check` can contact upstream APIs/targets; `--stdio` starts the MCP transport and
waits for a client. Example domains are not permission to send requests. The
existing [library/STDIO demos](examples/README.md) also contain live tool calls;
`make demo` and unfiltered tests are **not** offline shortcuts. Use the offline
selection in [Tests](#tests) instead.

```bash
# Health probe
python3 -m src.server health

# Run quick recon (needs live API)
python3 -m src.server run example.com --group quick

# Single check
python3 -m src.server check ssl example.com

# MCP STDIO (Claude Desktop / Hermes / Cursor)
python3 -m src.server --stdio
```

### Library

```python
from src.client import WebCheckClient

client = WebCheckClient(base_url="http://127.0.0.1:3000/api")
print(client.run("example.com", group="quick"))
print(client.check_one("ssl", "example.com"))
```

## MCP client config

```json
{
  "mcpServers": {
    "web-check": {
      "command": "python3",
      "args": ["-m", "src.server", "--stdio"],
      "cwd": "/absolute/path/to/web-check-mcp",
      "env": {
        "WEB_CHECK_BASE_URL": "http://127.0.0.1:3000/api"
      }
    }
  }
}
```

After `pip install web-check-mcp`:

```json
{
  "mcpServers": {
    "web-check": {
      "command": "web-check-mcp",
      "args": ["--stdio"],
      "env": {
        "WEB_CHECK_BASE_URL": "https://web-check.as93.net/api"
      }
    }
  }
}
```

Official registry metadata lives in [`server.json`](./server.json) (`io.github.secwork-hub/web-check-mcp`). Publish with `mcp-publisher` after the next PyPI release that includes the `mcp-name` marker above.

## Tool Reference

| Tool | Description |
|------|-------------|
| `webcheck_list_checks` | Catalog of endpoints / groups |
| `webcheck_health` | Probe API base reachability |
| `webcheck_run` | Parallel multi-check (default group=`quick`) |
| `webcheck_run_many` | Same checks across up to 50 hosts; per-host rollup under a wallclock budget (`budget_seconds`, default 60) — unfinished hosts returned as `remaining` |
| `webcheck_diff` | Fresh run vs last disk-cached snapshot (needs `WEB_CHECK_CACHE_DIR`) |
| `webcheck_ssl` | Certificate chain |
| `webcheck_dns` | DNS records |
| `webcheck_security` | Security preset bundle |
| `webcheck_headers` | HTTP headers |
| `webcheck_whois` | Domain WHOIS |

Env: `WEB_CHECK_BASE_URL`, `WEB_CHECK_TIMEOUT`, `WEB_CHECK_MAX_WORKERS`, `WEB_CHECK_MAX_CHARS`, `WEB_CHECK_CACHE_DIR`.

## Tests

```bash
python3 -m pytest tests/ -v -m "not integration"
```

This selects the offline fake-opener/temporary-cache suite. Tests marked `integration` can call live upstream tools and are outside this workflow; see [contribution checks and boundaries](CONTRIBUTING.md#running-tests). No live API is needed for the selected suite.

## Production Readiness Features (v0.4.0)

> These features are available on `main` (tagged `v0.4.0` / `v0.4.1` / `v0.4.2`). The latest published package remains v0.3.0; PyPI publication and MCP Registry listing are tracked in [#45](https://github.com/secwork-hub/web-check-mcp/issues/45).

### Reliability

**Retry Logic** - Auto-retries transient failures (5xx, connection errors) with exponential backoff (1s, 2s, 4s). Configure: `WEB_CHECK_MAX_RETRIES` (default: 3)

**Circuit Breaker** - Protects failing APIs. Per base_url tracking, opens after 5 failures, auto-recovers after 60s, fails fast when open.

**Input Validation** - Validates URLs, check names, groups, timeouts. Clear error messages instead of exceptions.

**Shared client state** - One long-lived client per MCP server: cache, circuit breakers, rate limiter and sticky-base selection now persist across tool calls (they were per-call and therefore dead before v0.4.0).

### Performance

**Caching** - TTL-based cache reduces redundant API calls. Configure: `WEB_CHECK_CACHE_TTL` (default: 300s). Stats in health endpoint. Set `WEB_CHECK_CACHE_DIR` for a persistent sqlite cache that survives MCP process restarts (also required by `webcheck_diff`).

**Rate Limiting** - Blocking token bucket actually throttles requests. Configure: `WEB_CHECK_RATE_LIMIT` (default: 1.0 req/s). Burst: 10 requests.

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `WEB_CHECK_BASE_URL` | `https://web-check.as93.net/api` | API base URL |
| `WEB_CHECK_TIMEOUT` | `25` | Request timeout (seconds) |
| `WEB_CHECK_MAX_WORKERS` | `6` | Parallel workers |
| `WEB_CHECK_MAX_CHARS` | `12000` | Max payload size |
| `WEB_CHECK_MAX_RETRIES` | `3` | Retry attempts |
| `WEB_CHECK_CACHE_TTL` | `300` | Cache TTL (seconds, 0=disabled) |
| `WEB_CHECK_RATE_LIMIT` | `1.0` | Requests per second |
| `WEB_CHECK_CACHE_DIR` | _(unset)_ | Opt-in dir for persistent sqlite cache + diff snapshots |

## Production Deployment

1. **Self-host Web Check API**: `docker run -p 3000:3000 lissy93/web-check`
2. **Set `WEB_CHECK_BASE_URL`**: Point to your instance
3. **Enable caching**: Configure `WEB_CHECK_CACHE_TTL`
4. **Configure rate limiting**: Adjust `WEB_CHECK_RATE_LIMIT`
5. **Monitor health endpoint**: Use cache/rate stats
6. **Use Docker**: Non-root user, healthcheck included

## License

MIT. Upstream Web Check © Alicia Sykes, MIT.

Not affiliated with Lissy93; thin agent-facing client only.
