## Problem and scope
One problem, motivation, minimal change and non-goals. Related issue if one exists. Distinguish wrapper changes from upstream/provider/target availability.

## Behavior and compatibility
Validation, CLI/MCP framing, cache/schema, retries/rate limits/timeouts or “none (docs-only)”. Note data/privacy/dependency implications and unchanged boundaries.

## Actual offline verification
Use the existing [contribution checks](https://gitlab.com/ameobius-ai/web-check-mcp/-/blob/main/CONTRIBUTING.md#running-tests). Record commands/environment, real results and unrun reasons:
- `python3 -m pytest tests/ -m "not integration"`: passed/deselected/failures; existing coverage result if collected:
- `ruff check .`, `ruff format --check .`, `mypy src/ --ignore-missing-imports`:
- For docs: finite links/anchors and contributor/template usability:
- Configured CI link/status, or explicitly absent/unrun (not green):

Do not use a live scan, health/provider request, lowered coverage or weakened assertions/security to obtain a pass. Metadata output/local PASS is not upstream availability, matrix execution or a security certification.

## Safety, risks and rollback
Synthetic temporary fixtures only; no private targets/endpoints/configs/paths, tokens, cache databases or raw logs. State compatibility/data risks, concrete rollback and any live effects (normally none for docs). Keep existing rate limits, authorization and [SECURITY.md policy](https://gitlab.com/ameobius-ai/web-check-mcp/-/blob/main/SECURITY.md#reporting-a-vulnerability) intact.
