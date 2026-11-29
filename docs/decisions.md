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
