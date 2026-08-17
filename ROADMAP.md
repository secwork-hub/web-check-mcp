# Web Check MCP — Roadmap

> Project tracking for the MCP wrapper around Lissy93/web-check OSINT API.
> Release claims follow published artifacts and package metadata, not feature names on `main`.

## Status Legend

- ✅ Done
- 🔧 In progress
- 📋 Planned
- 💡 Idea

---

## Release Status

| Surface | Current state | Notes |
|---|---|---|
| PyPI | `0.3.0` | Latest *published* package; 0.4.x tagged on GitHub, publication pending |
| `main` | `0.4.2` | v0.4.0 features + review-fix rounds v0.4.1/v0.4.2 available from source |
| GitHub tags and releases | `v0.4.0` / `v0.4.1` / `v0.4.2` | Cut from source; PyPI publication tracked in [#45](https://github.com/ameobius-ai/web-check-mcp/issues/45) |
| Official MCP Registry | Not published | Namespace migration and publishing are tracked in [#45](https://github.com/ameobius-ai/web-check-mcp/issues/45) |

> Features on `main` are not assumed to be available from PyPI until a release is published.

---

## v0.3.0 — Published Package

### Included

- [x] **Core MCP server** — 8 tools for run, SSL, DNS, security, headers, WHOIS, check listing and health
- [x] **31 OSINT checks** from the upstream API
- [x] **6 presets** — quick, security, server, quality, heavy and all
- [x] **CLI and STDIO transports** — manifest, list, health, run, check and MCP JSON-RPC
- [x] **Zero runtime pip dependencies** — Python 3.10+
- [x] **Parallel fan-out and API failover**
- [x] **Docker support** — non-root Python 3.12 image with healthcheck
- [x] **Automated CI and release workflow configuration**

---

## v0.4.0 / v0.4.1 / v0.4.2 — Tagged on GitHub (PyPI publication pending)

### v0.4.2 — Post-release review-fix round (2026-08-17)

- [x] Cache key includes `max_chars` (small-cap override calls no longer pollute the shared cache)
- [x] `run_many` clamps each host's timeout to the remaining wallclock budget (one slow host can't overshoot the budget minutes past)
- [x] `truncate_payload` list branch bounded at tiny caps (no `max_chars // 4 == 0` escape hatch)
- [x] Breaker-cooldown semantics documented where agents look (`webcheck_health` description, SKILL pitfalls)
- [x] `server.json` declares what registry installs actually deliver (0.3.0), `max_chars` schema gains `minimum`/`maximum`, CLI rejects non-positive `--max-chars`

### v0.4.1 — Review-fix round (2026-08-17)

- [x] `truncate_payload` negative-slice clamp + `max_chars` validation
- [x] `webcheck_run_many` wallclock budget with partial rollup + `remaining`
- [x] Circuit breakers record blocking failures (403/429/503/status 0)
- [x] `RateLimitTimeout` is non-retryable (no ~4× block multiplication)
- [x] Bad env degrades to defaults / in-memory cache instead of bricking the server
- [x] Byte-exact Content-Length framing (multibyte-safe)
- [x] Override clients share the process-level limiter/cache/breakers

### Delivered on `main` (v0.4.0)

- [x] **Production-readiness features** — retry, validation, circuit breaker, cache and token-bucket rate limiting ([#26](https://github.com/ameobius-ai/web-check-mcp/issues/26)–[#35](https://github.com/ameobius-ai/web-check-mcp/issues/35))
- [x] **Wave 4 client correctness** — initialization, validation, fallback and result handling repaired; full suite restored ([#39](https://github.com/ameobius-ai/web-check-mcp/issues/39), [#43](https://github.com/ameobius-ai/web-check-mcp/pull/43))
- [x] **Graceful STDIO disconnects** — BrokenPipe/EPIPE exits cleanly ([#40](https://github.com/ameobius-ai/web-check-mcp/issues/40), [#48](https://github.com/ameobius-ai/web-check-mcp/pull/48))
- [x] **Enforced request pacing** — thread-safe limiter applied to every HTTP attempt while cache hits remain free ([#41](https://github.com/ameobius-ai/web-check-mcp/issues/41), [#49](https://github.com/ameobius-ai/web-check-mcp/pull/49))
- [x] **Community and repository automation** — badges, Discussions, CodeQL, stale bot, Wave 4 docs and MCP integration tests ([#22](https://github.com/ameobius-ai/web-check-mcp/issues/22)–[#25](https://github.com/ameobius-ai/web-check-mcp/issues/25), [#36](https://github.com/ameobius-ai/web-check-mcp/issues/36)–[#38](https://github.com/ameobius-ai/web-check-mcp/issues/38))
- [x] **Required code-quality gates** — Ruff formatting/lint and mypy are green in CI ([#46](https://github.com/ameobius-ai/web-check-mcp/issues/46), [#47](https://github.com/ameobius-ai/web-check-mcp/pull/47))
- [x] **Node 24 Actions compatibility** — all permanent checkout steps use `actions/checkout@v7` ([#50](https://github.com/ameobius-ai/web-check-mcp/issues/50), [#51](https://github.com/ameobius-ai/web-check-mcp/pull/51))
- [x] **Enforced coverage floor** — coverage-enabled runs fail below 90% ([#42](https://github.com/ameobius-ai/web-check-mcp/issues/42), [#53](https://github.com/ameobius-ai/web-check-mcp/pull/53))
- [x] **Bounded optional telemetry** — Codecov upload has a 10-minute timeout and cannot mask required test/coverage results ([#52](https://github.com/ameobius-ai/web-check-mcp/issues/52), [#54](https://github.com/ameobius-ai/web-check-mcp/pull/54))
- [x] **Reliability features actually engaged in MCP mode** — one long-lived shared client per server (cache / circuit breakers / rate limiter / sticky base persist across tool calls; previously per-call and dead), thread-safe cache + breakers, blocking rate-limiter acquire (the old `timeout=0.0` call never throttled)
- [x] **Persistent disk cache** — opt-in sqlite cache via `WEB_CHECK_CACHE_DIR` survives MCP process restarts (stdlib only, default off)
- [x] **`webcheck_diff` tool** — fresh run vs last disk-cached snapshot; per-check added/removed/changed deltas
- [x] **`webcheck_run_many` tool + `redops-seed` preset** — batch checks across up to 50 hosts through the shared limiter/cache with per-host rollup; passive first-pass preset feeding active recon tools

### Release Gate

- [x] Migrate the MCP namespace from `io.github.AMEOBIUS-space` to `io.github.ameobius-ai` ([#45](https://github.com/ameobius-ai/web-check-mcp/issues/45)) — `server.json` + README `mcp-name` marker
- [x] Align package and server metadata at `0.4.0` as part of the release change
- [x] Create the `v0.4.0` tag/GitHub Release once the marker is present in the README
- [ ] Publish the package and submit to the official MCP Registry after the new marker is present in the published README ([#45](https://github.com/ameobius-ai/web-check-mcp/issues/45))

### Candidate Follow-ups

- [ ] **GitHub Pages** — static documentation site
- [ ] **Performance benchmarks** — track CI duration, package size and Docker image size

### Ideas

- [ ] Streaming responses for long-running checks
- [ ] Custom check groups via configuration
- [ ] Webhook notifications for security alerts
- [ ] Multi-tenant support for self-hosted instances
- [ ] Plugin system for custom checks

---

## Infrastructure Status

| Capability | Status | Evidence |
|---|---|---|
| Multi-OS / multi-Python CI | ✅ | Python 3.10–3.12 on Ubuntu plus Python 3.12 on macOS |
| Ruff and mypy gates | ✅ | Pinned Ruff 0.16.2 and mypy 2.3.0 |
| Coverage regression gate | ✅ | `fail_under = 90` in `.coveragerc` |
| Codecov telemetry | ✅ | Optional upload is bounded and non-blocking |
| CodeQL | ✅ | Required analysis workflow is green |
| Security scans | ✅ | pip-audit and Bandit run in CI |
| Docker build/smoke | ✅ | Image build and manifest smoke are required checks |
| Stale issue automation | ✅ | Dedicated workflow enabled |
| GitHub Discussions | ✅ | Enabled via #23 |
| Release automation | 🔧 | Workflow exists; next public release is gated by [#45](https://github.com/ameobius-ai/web-check-mcp/issues/45) |
| Official MCP Registry | 📋 | Namespace migration and publication tracked in [#45](https://github.com/ameobius-ai/web-check-mcp/issues/45) |

---

## Quality Snapshot

| Metric | Current state |
|---|---|
| Test suite | 141 tests; complete CI matrices green |
| Coverage | 90% minimum enforced |
| Required PR checks | 10/10 across test, lint/type, security, Docker, manifest and CodeQL |
| Runtime support | Python 3.10–3.13 package metadata; CI exercises 3.10–3.12 |
| Runtime dependencies | Zero third-party pip dependencies |
| Published package | `web-check-mcp` 0.3.0 |

Volatile issue/commit counters and unmeasured size claims are intentionally omitted; linked issues, CI and published artifacts are the source of truth.

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup and guidelines.

## Security

See [SECURITY.md](SECURITY.md) for vulnerability reporting.

## License

MIT — see [LICENSE](LICENSE) for details.

---

*Last reviewed: 2026-08-08.*
