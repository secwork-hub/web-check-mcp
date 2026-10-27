> Public issue: use invented inputs, not customer/target data, internal endpoints/configs, paths, tokens or raw logs. Sensitive details follow [SECURITY.md](https://gitlab.com/ameobius-ai/web-check-mcp/-/blob/main/SECURITY.md#reporting-a-vulnerability).

## Problem and smallest proposal
Which wrapper task is missing, and why do the existing tools/CLI not cover it? Distinguish wrapper behavior from a capability or availability change that belongs to upstream Web Check or a provider.

## Scope and non-goals
Minimal input/output shape, affected validation/cache/transport/API boundaries and what remains unchanged. Note dependency or privacy implications; do not assume live scanning, new services, paid APIs or broader target authority.

## Offline validation and alternatives
Which existing [synthetic fixtures/checks](https://gitlab.com/ameobius-ai/web-check-mcp/-/blob/main/CONTRIBUTING.md#running-tests) would demonstrate the change? Expected fake response/result, compatibility needs and alternatives. Do not require a live probe or security-certification claim as evidence.

## Risks and rollback
Data/cache compatibility, retries/rate-limit/timeout effects and how to back out the change. No live setup, credentials, deployment or bypass instructions.
