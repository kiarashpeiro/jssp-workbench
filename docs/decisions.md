# Architecture / policy decision records

## ADR-001 — ortools pinned to 9.12.4544 (2026-11-29)

`job-shop-lib==1.7.2` declares `ortools>=9.9,<9.13`. A newer ortools (9.15.6755,
released 2026-01-14, with meaningful CP-SAT scheduling improvements) was evaluated
and **rejected**: installing it would break the declared dependency envelope of a
core dependency and require `--no-deps` style hacks that are incompatible with the
project's reproducibility contract.

Consequences:

- CP-SAT results are pinned to `ortools==9.12.4544`; the exact version is recorded
  in every leaderboard row and in the Docker image pin.
- Revisit when `job_shop_lib` relaxes its upper bound; the bump is then a one-line
  change plus a full re-run of the leaderboard baseline.


## ADR-002 — requirements.lock is a version-pinned snapshot, not yet a hashed lock (2026-11-29)

`requirements.lock` pins exact versions of the full environment (including
transitives) and is the input the Docker image installs from. It does not yet
carry per-artifact `--hash` pins as `pip-compile --generate-hashes` or
`uv export --hashes` would produce.

Consequences:

- Rebuilds resolve the same versions unless a wheel disappears from PyPI; a
  hashed lock would also protect against artifact tampering/substitution.
- Upgrade path: generate a hashed lock and switch the Dockerfile to
  `pip install --require-hashes -r requirements.lock`; the leaderboard's
  `requirements_lock_sha256` field already ties rows to whatever lock exists.
