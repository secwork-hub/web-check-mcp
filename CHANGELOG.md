# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.4.0] - 2026-08-16

> Release tracked in [#45](https://github.com/ameobius-ai/web-check-mcp/issues/45).

### Added

#### Agent-scale tools

- `webcheck_run_many` — batch recon for up to 50 hosts with per-host rollup
- `webcheck_diff` — fresh run vs last disk snapshot delta (needs `WEB_CHECK_CACHE_DIR`)
- `redops-seed` preset tuned for recon flywheel use with openindex-mcp
- `DiskCache`: sqlite-backed response cache + snapshots (`WEB_CHECK_CACHE_DIR`, `WEB_CHECK_CACHE_TTL`)
- Shared-client fix: rate limiter is now blocking and applied to every real HTTP
  attempt (retries and fallback bases included); cache hits stay free

#### Production Readiness

- Retry logic with exponential backoff (`WEB_CHECK_MAX_RETRIES`)
- Circuit breaker protection for failing APIs
- Input validation for URLs, check names, groups and timeouts
- In-memory TTL cache (`WEB_CHECK_CACHE_TTL`)
- Token-bucket rate limiting (`WEB_CHECK_RATE_LIMIT`)
- Health telemetry through `cache_stats` and `rate_limit_stats`

#### Repository Capabilities

- README coverage/download/security badges
- GitHub Discussions, CodeQL and stale-issue automation
- MCP STDIO integration tests and expanded Wave 4 regressions

### Changed

- Applied the thread-safe rate limiter to every real HTTP attempt, including retries and fallback bases, while keeping cache hits free
- Restored required Ruff formatting/lint and mypy gates with pinned tool versions
- Upgraded all permanent checkout steps to `actions/checkout@v7` and the native Node 24 runtime
- Added a 10-minute bound and step-level non-blocking policy to optional Codecov telemetry

### Fixed

- Repaired Wave 4 client initialization, validation, fallback, retry and result-handling regressions
- Made STDIO shutdown graceful when a host disconnects with BrokenPipe/EPIPE
- Connected the previously unused rate limiter to the request path and exposed coherent health statistics

### Security and CI

- Added CodeQL analysis
- Enforced a 90% coverage floor through `.coveragerc`
- Kept required tests and coverage independent from optional Codecov availability
- Preserved pip-audit, Bandit, Docker and manifest smoke checks

### Testing

- Expanded the suite to 161 tests
- Validated Python 3.10, 3.11 and 3.12 on Ubuntu plus Python 3.12 on macOS
- Maintained complete 10/10 CI, security, Docker and CodeQL matrices through the infrastructure hardening changes

## [0.3.0] - 2026-08-07

### Added

#### Core Features

- **MCP Server** with 8 tools: `webcheck_run`, `webcheck_ssl`, `webcheck_dns`, `webcheck_security`, `webcheck_headers`, `webcheck_whois`, `webcheck_list_checks`, `webcheck_health`
- **31 OSINT checks** wrapped from Lissy93/web-check API
- **6 check presets**: `quick`, `security`, `server`, `quality`, `heavy`, `all`
- **CLI interface** with subcommands: `list`, `health`, `run`, `check`, `--manifest`, `--stdio`
- **Parallel fan-out** for multi-check runs via ThreadPoolExecutor
- **Payload truncation** to prevent agent context overflow (default 12000 chars)
- **Dual-mode STDIO framing** (NDJSON + Content-Length auto-detection)
- **Tool annotations** (`readOnlyHint`, `openWorldHint`) for MCP clients

#### Infrastructure

- **GitHub Actions CI** — multi-OS (Ubuntu, macOS), multi-Python (3.10, 3.11, 3.12)
- **Docker image** — python:3.12-slim based, non-root user, healthcheck
- **docker-compose.yml** — self-host option with upstream web-check
- **Automated PyPI publishing** via release workflow on tag push
- **GitHub Releases** with auto-generated changelog
- **Dependabot** for pip, github-actions, docker ecosystems
- **Codecov integration** for coverage tracking
- **Security scanning** via pip-audit and bandit
- **Pre-commit hooks** with ruff

#### Documentation

- **SECURITY.md** — vulnerability reporting policy
- **CONTRIBUTING.md** — developer guide with setup instructions
- **ROADMAP.md** — project tracking and status
- **Issue templates** — bug report and feature request
- **PR template** — with review checklist
- **README.md** — comprehensive usage guide with examples

#### Testing

- **52+ unit tests** covering client, server, and STDIO modules
- **90%+ code coverage** (pytest-cov)
- **Mocked network** tests via FakeOpener fixture
- **Integration tests** for MCP STDIO handshake

### Changed

- **Zero third-party dependencies** — Python 3.10+ stdlib only
- **Multi-base failover** — automatic fallback between web-check.xyz and web-check.as93.net
- **Smart URL normalization** — adds `https://` and `/api` suffix automatically
- **Type hints** throughout codebase for better IDE support

### Fixed

- **mypy type error** in `client.py:405` — sorted() with None values
- **Version sync** between pyproject.toml and server.json
- **Dockerfile security** — removed editable install, added non-root user

### Security

- Non-root Docker user
- SSL verification enabled by default
- Timeout enforcement on all requests (default 25s)
- No secrets in codebase (all via environment variables)
- Dependabot for automated vulnerability updates

## [0.2.0] - 2026-07-25

### Added

- Initial release
- Basic MCP server implementation
- Core OSINT checks wrapper
- CLI interface
- Docker support

## [0.1.0] - 2026-07-25

### Added

- Project scaffolding
- Initial client implementation

[Unreleased]: https://github.com/ameobius-ai/web-check-mcp/commits/main
[0.3.0]: https://github.com/ameobius-ai/web-check-mcp/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/ameobius-ai/web-check-mcp/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/ameobius-ai/web-check-mcp/releases/tag/v0.1.0
