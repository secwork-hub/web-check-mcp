# Contributing to Web Check MCP

## Development Setup

1. Clone repository
2. Create virtual environment
3. Install with dev dependencies

Use Python **3.10+** from a checkout. The runtime is standard-library only; development tools are optional dependencies in [pyproject.toml](pyproject.toml). These commands use a POSIX shell:

```bash
git clone https://gitlab.com/ameobius-ai/web-check-mcp.git
cd web-check-mcp
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]' 'ruff==0.16.2' 'mypy==2.3.0'
```

The ruff/mypy versions above match the existing [GitHub CI source](.github/workflows/ci.yml). Installation may fetch build/development packages; it is not the offline wrapper check. No Web Check service, target credentials or API setup is needed for the selected tests.

## Running Tests

Use pytest with verbose output

For this repository's **offline** workflow use the selection already linked at the top of [README](README.md):

```bash
python3 -m pytest tests/ -m "not integration"
```

For the existing coverage report, the same selection can use:

```bash
python3 -m pytest tests/ -m "not integration" --cov=src --cov-report=term-missing
```

Keep the existing [.coveragerc](.coveragerc) coverage requirement and assertions unchanged. Record the actual passed/deselected counts, coverage and failures; a selected success is not proof that all checks passed.

Selected HTTP cases inject fake openers; cache cases use temporary files, and STDIO cases use in-memory streams or a short-lived child process with pipes. No listener or upstream service is needed. Use [FakeOpener examples](tests/test_webcheck.py) and the existing [STDIO fixtures](tests/test_stdio.py) instead of a real target.

Do **not** treat plain `pytest`, `make test` or `make demo` as an offline shortcut. [Integration tests](tests/test_integration.py) include real upstream tool calls; the `integration` marker above deliberately excludes them. `make demo` includes a health probe. [Live smoke](scripts/live_smoke.py), CLI `health` / `check` / `run`, and MCP health/scan tools can contact upstream APIs and targets; they are outside this offline contribution workflow. An example domain is not permission to make a live request.

`python3 -m src.server --manifest` and `python3 -m src.server list --group quick` print local metadata only. Their success does not establish upstream, provider or target availability and is not a security certification.

## Code Quality

Run ruff for linting and mypy for type checking

```bash
ruff check .
ruff format --check .
mypy src/ --ignore-missing-imports
```

Run checks without `--fix` when reporting a baseline. Do not hide a failure with ignored errors, lowered coverage, removed assertions or changed test selection beyond the established offline marker. The GitHub workflow file describes its own matrix/jobs, not proof they ran on GitLab. If no GitLab CI is configured, record **absent**, not green; if configured CI is pending/failed/unrun, report that status rather than substituting a local pass.

## Safe wrapper reproductions

Use invented URLs such as `https://site.example/`, a small fake upstream response and temporary cache directories. Never submit customer/real target inventories, internal base URLs or paths, credentials, headers with secrets, stored cache databases or raw logs. Redact before sharing. Keep the exact wrapper command/tool name, input shape, fake status/payload, expected result and sanitized actual result/exit code.

Separate **wrapper behavior** (validation, transport framing, cache, retries, truncation) from upstream Web Check behavior, provider responses and target reachability. A public API rate limit/challenge, provider error or unavailable target is not by itself a wrapper regression. Mock these responses; do not verify them by repeatedly probing public bases or bypassing TLS, rate limits or access controls. Existing [timeouts, workers and rate limits](README.md#production-readiness-features-v040) remain in effect; this guide grants no authority to scan or expand scope.

Security-sensitive reports follow the existing [SECURITY.md channels and scope](SECURITY.md#reporting-a-vulnerability), including the upstream boundary. This guide adds no support versions, response promises or safety guarantees.

## Commit Messages

Follow Conventional Commits specification

## Pull Requests

1. Fork and create feature branch
2. Add tests for new features
3. Ensure all checks pass
4. Submit PR with clear description

See ROADMAP.md for project status and priorities.

## GitLab issue and merge-request entry

Use **Bug**, **Feature** or **Documentation** in the GitLab issue-template selector and **Default** for merge requests. Definitions live in [.gitlab/issue_templates](.gitlab/issue_templates) and [.gitlab/merge_request_templates](.gitlab/merge_request_templates); existing GitHub templates remain separate and unchanged.

Keep one reviewable problem. State scope/non-goals, synthetic reproduction, actual checks, compatibility/data risks and rollback. Call out any runtime/schema/cache changes, or write “none” for docs-only work. Never obtain a pass by weakening the existing checks or security policy.
