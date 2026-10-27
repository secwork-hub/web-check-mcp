> Public issue: invented inputs and fake responses only. Never paste private target inventories, internal base URLs/paths, credentials, cache databases or raw logs. Sensitive reports use [SECURITY.md](https://gitlab.com/ameobius-ai/web-check-mcp/-/blob/main/SECURITY.md#reporting-a-vulnerability).

## Problem and component
What happened and what did you expect? Name the wrapper version/commit, CLI command, library method or MCP tool. Separate wrapper behavior from upstream Web Check/provider/target availability; “unknown” is valid without a live probe.

## Synthetic reproduction
Use a small invented URL/input shape and fake opener/status/payload, referring to an existing [offline fixture](https://gitlab.com/ameobius-ai/web-check-mcp/-/blob/main/CONTRIBUTING.md#running-tests). Do not run health/scan tools or contact an upstream/real target for this issue.

```text
Wrapper component / input shape:
Invented URL and fake response (no request to make):
Expected wrapper result:
Sanitized actual result and exit code:
```

## Environment and actual checks
- Version/commit, Python version and OS:
- Relevant cache/retry/transport mode (invented values, no private config):
- Exact offline test/check command, actual result or reason not run:
- CI link/status if available; absent, pending or failed is not green:

A rate limit, challenge, unavailable provider/target or successful metadata print does not certify security or prove a wrapper regression. Preserve the authorized scope and existing rate limits.
