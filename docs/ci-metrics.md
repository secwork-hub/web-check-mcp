# CI Artifact Metrics

The CI workflow publishes a short **informational** table in the GitHub Actions job summary after building the project artifacts. The table makes the current artifact footprint visible to contributors without adding a performance regression gate or an external telemetry dependency.

| Metric | What it measures | Availability behavior |
| --- | --- | --- |
| Wheel artifact | Size of the local wheel built with `pip wheel --no-deps` | Reported as `unavailable` when the wheel cannot be located. |
| Docker image | Local byte size of `web-check-mcp:metrics` after `docker build` | Reported as `unavailable` when Docker cannot return an image size. |
| Artifact build time | Elapsed seconds for the metrics job's wheel and Docker build collection | Reported as `unavailable` when the timer cannot be computed. |

> These values are **not** fixed budgets, historical benchmarks, or pass/fail thresholds. Hosted runners, caches, operating systems, and base images vary. The summary is a lightweight observation point that can inform a later, deliberately scoped decision about regression budgets.

The formatter lives in `scripts/ci_metrics.py`. It uses only the Python standard library, accepts explicit byte and duration values, and makes no network calls. This keeps its unit tests deterministic and allows the CI summary step to tolerate missing measurements without failing a pull request or a `main` build.

The existing CI workflow also supports a manual run through `workflow_dispatch`. This is a verification path for API-published branches; it does not replace, relax, or add any required pull-request checks.
