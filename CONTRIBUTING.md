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

The current [integration fixtures](tests/test_integration.py) use an injected synthetic opener (`fallback=False`) and a pipe-only STDIO handshake, not a live upstream. The existing native [.gitlab-ci.yml](.gitlab-ci.yml) runs the **full suite without marker deselection**; retain that required gate. The selected commands above remain useful but are not a substitute for it. `make demo` includes a health probe. [Live smoke](scripts/live_smoke.py), CLI `health` / `check` / `run`, and MCP health/scan tools can contact upstream APIs and targets; they are outside this offline contribution workflow. An example domain is not permission to make a live request.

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

## Check local distributions without publishing

This optional maintainer rehearsal builds the **committed `HEAD`**, not uncommitted edits. Start from a clean checkout with Git, `tar`, a POSIX shell and Python **3.10+**; do not put the checkout on `PYTHONPATH`. The current [package contract](pyproject.toml) declares **web-check-mcp 0.4.2**, the [MIT license](LICENSE) and no third-party runtime dependencies. Keep the existing [test and coverage checks](#running-tests) and native CI gate; this local artifact check does not replace them.

The subshell creates a disposable source copy, wheel/sdist and **two separate fresh install environments**, outside the source directory. It clears wrapper settings only for this run so no inherited cache directory is opened or private API base printed. Build/installation may download tooling; the help, manifest and quick-list commands below are offline metadata checks. They send no Web Check, provider or target request and need no service or credentials.

```bash
(
  set -eu
  unset WEB_CHECK_BASE_URL WEB_CHECK_TIMEOUT WEB_CHECK_MAX_CHARS WEB_CHECK_MAX_WORKERS
  unset WEB_CHECK_CACHE_DIR WEB_CHECK_CACHE_TTL WEB_CHECK_RATE_LIMIT WEB_CHECK_MAX_RETRIES
  work=$(mktemp -d "${TMPDIR:-/tmp}/web-check-dist.XXXXXX")
  trap 'rm -rf -- "$work"' EXIT
  mkdir "$work/source" "$work/neutral"
  git archive HEAD | tar -x -C "$work/source"
  python3 -m venv "$work/build"
  "$work/build/bin/python" -m pip install build
  "$work/build/bin/python" -m build --outdir "$work/dist" "$work/source"
  cd "$work/neutral"
  n=0
  for artifact in "$work"/dist/*.whl "$work"/dist/*.tar.gz; do
    n=$((n + 1))
    env="$work/install-$n"
    python3 -m venv "$env"
    "$env/bin/python" -m pip install "$artifact"
    "$env/bin/python" - "$artifact" <<'PYCODE'
import hashlib, importlib.metadata as md, pathlib, sys
import src
assert pathlib.Path(src.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix).resolve())
assert src.__version__ == md.version("web-check-mcp")
p = pathlib.Path(sys.argv[1])
print(p.name, md.version("web-check-mcp"))
print("artifact sha256:", hashlib.sha256(p.read_bytes()).hexdigest())
PYCODE
    "$env/bin/web-check-mcp" --help > /dev/null
    "$env/bin/web-check-mcp" --manifest > "$work/manifest-$n.json"
    "$env/bin/web-check-mcp" list --group quick > "$work/quick-$n.json"
    "$env/bin/python" - "$work/manifest-$n.json" "$work/quick-$n.json" <<'PYCODE'
import json, sys
from src.client import CHECK_GROUPS, CHECKS
m = json.load(open(sys.argv[1]))
q = json.load(open(sys.argv[2]))
assert m["server"]["name"] == "web-check-mcp"
assert len(m["tools"]) == 10 and m["config"]["check_count"] == len(CHECKS) == 31
assert len(q) == 6 and [item["name"] for item in q] == CHECK_GROUPS["quick"]
print("Manifest OK: 10 tools, 31 checks")
print("Quick:", ", ".join(item["name"] for item in q))
PYCODE
  done
)
```

Expect two artifact names/versions and SHA256 values, followed **for each artifact** by:

```text
Manifest OK: 10 tools, 31 checks
Quick: get-ip, status, headers, dns, ssl, redirects
```

Successful completion exits `0`; the trap removes the source/build/install directories and temporary JSON files. Hashes identify the actual inputs tested, not a promise of byte-identical builds across timestamps/tooling. The checks are local wrapper/package readiness, **not** published-PyPI availability, release approval, security certification or all-platform coverage. The existing [Quick Start](README.md#first-run--local-metadata-only) explains the safe runtime boundary. Do not run the live library/STDIO demos, `make demo`, live smoke, `health`, `check`, `run` or scanning tools as a packaging check. Nothing here tags, uploads or publishes a package.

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
