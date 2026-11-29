# JSSP Workbench — build workflow (fan-out + judge gates)

This document is the executable blueprint of the project. Every phase below ends with a
**judge gate**: an independent reviewer agent performs a critical, scientific review of the
phase artifacts, findings are fixed, and the phase only closes when no P0/P1 findings remain.
Every closed phase is committed and pushed to GitHub as its own step.

> Note on mechanism: fan-out is implemented with parallel subagents (research waves) and
> judge agents (review waves). The review–fix–re-review cycle repeats per phase until clean.

## Severity rubric (used by all judges)

- **P0 — blocker.** Wrong results, infeasible schedules, unreproducible claims, broken builds,
  license/attribution violations, scientific claims not supported by the code.
- **P1 — major.** Methodological weakness that would draw reviewer criticism at IISE/WSC/JOSS
  (e.g., missing statistical test, non-deterministic benchmarking, unpinned dependency).
- **P2 — minor.** Style, docs, naming, perf nits. Fixed opportunistically; does not block a phase.

## Phase map

| # | Phase | Fan-out (parallel work) | Judge gate focus |
| --- | --- | --- | --- |
| 0 | Research | 5 agents: data sources · job_shop_lib API · CP-SAT · dispatch rules + OOD literature · reproducibility/JOSS | Are claims cited? Versions verified live? |
| 1 | Scaffold | pins, license, README, workflow doc | Pin completeness, license correctness |
| 2 | Instance I/O | loader · Taillard parser · 3-way verifier · checksums | Parser correctness vs published ft06/ta instances; provenance recorded |
| 3 | Solvers | CP-SAT model · SPT/MWKR wrappers · independent validator | Feasibility of every schedule; determinism; gap computation vs BKS |
| 4 | OOD evaluation | utilization shift · machine-count change · breakdowns · stats harness (Wilcoxon) | Perturbation invariants; statistical soundness; no in-distribution-only claims |
| 5 | Visualization + web app | Gantt wrappers + animation · FastAPI app · browser GUI tests | Correct rendering; upload/race flow works end-to-end |
| 6 | Leaderboard + infra | leaderboard records + env snapshot · Dockerfile + compose · GitHub Actions CI | Pinning strategy; CI actually builds image; record schema self-describing |
| 7 | Full audit loop | judge re-reviews repo as a whole | Zero P0/P1 across all phases; README claims match reality |
| 8 | Wrap-up | README final · paper roadmap · project skill | Consistency of academic-launch story |

## Loop policy

After each judge report: fix every P0 and P1, re-run the phase's tests, then re-submit to the
judge. Stop looping when the judge reports no P0/P1 findings. Push once per closed phase, so
GitHub history mirrors the workflow.
