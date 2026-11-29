# Judge Review #2 — JSSP Workbench (fix verification + fresh pass)

- **Judge:** independent review agent (review-only; no source files modified)
- **Date:** 2026-11-29
- **Commits reviewed:** `bad4956` ("fix(judge-r1): resolve 1 P0 + 8 P1 + 6 P2 from independent review") + `5d5a3b7` ("fix(docker): install lock + app into /opt/venv"), on top of round-1 HEAD `fc8377c`
- **Rubric:** unchanged from round 1 (P0 blocker / P1 major / P2 minor)

> Numbering note: the round-1 verdict line said "8 P1", but review-1.md contains **7** numbered P1 findings (F2–F8) and 6 P2s (F9–F14), i.e. 14 findings total: 1 P0 + 7 P1 + 6 P2. This report verifies all 14 numbered findings.

## 1. Test suite, lint, CI

```
pytest        --> 71 passed, 0 failed (18.8 s; 38 benign deprecation warnings), exit 0
ruff          --> ruff check src tests scripts: "All checks passed!"
gh run list   --> 46283952953  completed  success  "fix(docker): install lock + app into /opt/venv"  (2026-11-29T16:25:42Z, 1m41s)
                  46227812257  completed  failure  (the superseded bad4956 Docker job — lock installed into builder
                              site-packages; runtime lacked job_shop_lib; fixed by 5d5a3b7)
                  46225773027  completed  success  (round-1 HEAD)
```

The Docker regression introduced in `bad4956` was correctly diagnosed and fixed in `5d5a3b7`: the new Dockerfile builds a self-contained `/opt/venv` in the builder (lock first, then `pip install --no-deps .` for the app), copies the venv into the runtime stage, and sets `PATH`. The newest CI run is green, including the in-image runtime check and the `/healthz` smoke test.

## 2. Verification performed by this judge (reproduction of round-1 evidence)

1. **orb07 sweep re-run.** All 162 bundled instances × {spt, mwkr} × {giffler-thompson, non-delay}: **zero crashes**; all schedules pass the independent validator. `CPSATSolver.solve(orb07)` → **OPTIMAL, makespan 397** (= the known orb07 optimum). `POST /api/race` with orb07 uploaded in Taillard pairs format, `with_cp_sat=true` → **200** with all three solver results.
2. **Median recomputation from regenerated `results/ood_eval.json`.** All **18/18** `median_delta` values in the regenerated `results/ood_summary.md` now equal the true sample median of their paired deltas (zero deltas included, as documented in the new docstring).
3. **Holm correction verified.** `results/ood_summary.md` carries the new `p_holm` column (18-test family; e.g. all p=0.03125 rows → 0.5625 = min(1, 18·0.03125)) plus an explicit exploratory-n note. `holm_adjust` implements the standard step-down with monotonicity (unit-tested; hand-checked on [0.01, 0.04, 0.03] → [0.03, 0.06, 0.06]).
4. **BKS contradiction demos on the new code.** `ft06` wrong optimum → raises; `ft06` lb=999 > best → raises; `yn2` ub=100 < best → raises; `ta01` wrong optimum → raises. A merely loose `upper_bound=99999` on ft06 correctly passes (advisory, not a contradiction) with `cross_check_fields=["upper_bound"]`. Flags verified: ta01/ta07/swv01/swv03 → `is_optimal=True`, `cross_checked=True`, fields compared.
5. **Data verification pipeline run.** `python scripts/verify_data.py` → `native: 162/162 OK`, `orlib: 82/82 semantic matches`, `bks: 38 cross-checked`, **0 failures**; registry matches the committed `data/verification/registry.json` (only `generated_utc` differs). The committed `ORLIB_JOBSHOP1_SHA256` pin matches the cached `jobshop1.txt` bytes exactly.
6. **Leaderboard rows.** All 24 rows carry `environment.requirements_lock_sha256 = 77714e2b…` which equals the sha256 of the committed `requirements.lock` (verified byte-for-byte); `bks` blocks now include `cross_check_fields`. No row carries a `docker_image_digest` (runs were local; README wording now scopes the digest to in-image runs).
7. **RL plugin smoke.** `solve_with_policy(ft06, RandomPolicy(seed=1))` → valid schedule, deterministic across repeats; the SPT-equivalent policy test reproduces SPT's makespan exactly.

## 3. Disposition of round-1 findings

| # | Round-1 finding | Status | Evidence |
|---|---|---|---|
| F1 | [P0] G&T conflict set empties on zero-duration ops; both solvers crash on orb07 | **RESOLVED** | `dispatch.py` conflict set now `(c.est < ec_min or c is best)` — the argmin-EC op always belongs to the set, matching the literature definition in the zero-duration edge. Sweep: no crashes anywhere; CP-SAT solves orb07 to proven optimum 397; race API returns 200. Regression tests added at the solver level (`test_ood.py::test_orb07_zero_duration_all_sgs_configs`) and the API level (`test_webapp.py::test_race_orb07_upload_with_zero_duration_ops`). |
| F2 | [P1] `median_delta` not the median (18/18 rows wrong) | **RESOLVED** | `statistics.median(deltas)` over all paired deltas, zero-inclusion documented in the docstring; 18/18 recomputed rows match the artifact; dedicated unit test (`test_median_delta_is_true_median`) pins both the even-n case and the zero-inclusion convention. |
| F3 | [P1] BKS flags wrong for proven-optimal ta01–ta10 / swv01–05 | **RESOLVED** | All 15 entries now `is_optimal=True` with tightened provenance strings; `test_bks_flags_consistent_with_native_optima` guards the table against future drift. |
| F4 | [P1] BKS cross-check weaker than documented | **RESOLVED** | Every present native field (`optimum`, `lower_bound`, `upper_bound`) is compared; genuine contradictions raise (4/4 demos above); impossible-bound checks added; `cross_check_fields` exposes what was compared, `cross_checked` only set for table entries. Three focused tests cover raise/advisory/fallback paths. Residual (documented here, not blocking): on a *non-optimal* table entry, a native `optimum` **below** the table's best-known value would not raise — theoretically a contradiction, practically unreachable because open bundled instances carry `optimum=None`. |
| F5 | [P1] Repro chain gaps + README overclaim | **RESOLVED** (residuals → new P2s N4, N5) | README rewritten accurately (rows record the lock sha256; digest scoped to in-image runs; "CI exports the built image id"). Dockerfile installs `requirements.lock` (transitives version-pinned) into `/opt/venv`, app with `--no-deps`; base image still digest-pinned; CI green. Lock sha256 recorded in **all 24 rows** and byte-verified. Editable `-e git+…` line removed from the lock. |
| F6 | [P1] 18 uncorrected Wilcoxon tests | **RESOLVED** | `holm_adjust` (correct Holm–Bonferroni step-down) applied across the test family; `p_holm` column in the regenerated table; explicit small-n/exploratory note in both `run_ood_eval.py` and `results/ood_summary.md`. |
| F7 | [P1] README status table + dispatch-rule attribution | **RESOLVED** | Feature table now ✅-accurate; rules described as **first-party** G&T/non-delay with literature-exact tie-breaking; explicit paragraph clarifying `job_shop_lib` is used for loading/metadata/rendering only. |
| F8 | [P1] CP-SAT final validation omitted unavailability | **RESOLVED** | `cp_sat.py` now calls `assert_valid(instance, ops, unavailability=unavailability)` — same guarantee strength as the dispatch path. |
| F9 | [P2] split_machines docstring vs dead code | **RESOLVED** | Docstring rewritten ("jobs holding more than one operation … are rejected"); the dead alternation branch deleted; behavior for valid (≤1 op/job/machine) inputs unchanged. |
| F10 | [P2] /api/race 500 on empty selection; no size guards | **RESOLVED** | Empty selection → 400; all-invalid rules → 400; uploads >200k chars → 413 (verified); >10k ops → 400 with CLI pointer; tests added. Residual → new P2 N3. |
| F11 | [P2] research doc 02 ta01 "20x20" | **RESOLVED** | Now "Taillard 15x15" (diff verified). |
| F12 | [P2] `file_sha256` dead code; no data checksum | **RESOLVED** | Helper removed; `fetch_url` verifies an optional pinned sha256 **including for cached bytes**; `ORLIB_JOBSHOP1_SHA256` committed and verified against the actual OR-Library bytes; `load_jobshop1` pins by default. |
| F13 | [P2] banker's rounding undocumented | **RESOLVED** | `math.floor(d*scale + 0.5)` round-half-up, documented as part of the seeded protocol; tests updated; regenerated artifacts reflect the new rule (e.g. spt util-all-1.1 mean 887.3 → 888.2; perturbed `matrix_hash` values changed as expected while baseline/split/breakdown hashes are unchanged). |
| F14 | [P2] 3-way verification only spot tests | **RESOLVED** | `scripts/verify_data.py` runs the full pipeline (162 native loads+validate, 82 OR-Library semantic comparisons, 38 BKS cross-checks; 0 failures) and commits `data/verification/registry.json`; `instance_io.py` docstring now points to it. |

**Score: 14/14 RESOLVED, 0 PARTIAL, 0 NOT RESOLVED.** Two findings (F4, F5, F10) carry small residuals that are tracked as new P2s below rather than re-opening the findings.

## 4. New findings (fresh pass over changed files)

No new P0 or P1 findings. The new code (callable-rule hook, `rl_policy.py`, BKS rewrite, webapp guards, sha-pinned fetch, lock-hash recording, Holm correction, verify_data pipeline, venv-based Dockerfile) was read in full and empirically exercised; the following are P2s:

- **[P2] N1 — swv01–05 provenance string cites a source that does not contain them.** `bks.py:41-45` lists `"jjvh archive (Opt.); Taillard best_lb_up.txt"` for swv01–05, but Taillard's `best_lb_up.txt` (fetched and searched during this review) contains no swv entries — it covers ta01–ta80 only. The values and the `is_optimal=True` flag remain supported by two real sources (jjvh "Opt." and `job_shop_lib` native `optimum`), so this is a citation-accuracy fix: drop "; Taillard best_lb_up.txt" from the five swv strings.
- **[P2] N2 — native `lower_bound` passthrough lost for table-absent instances.** In the rewritten `bks_for`, the `lower = native_lb` merge now lives only inside the table-entry branch, so instances without a BKS table entry no longer surface their native lower bound: `la40` (native lb=ub=opt=1222) → `lower_bound=None` (previously 1222), `swv06` (native lb 1630 / ub 1671, no optimum) → `lower_bound=None` (previously 1630). Gap values are unaffected (they are `None` either way without a best-known value), and no current leaderboard row hits these instances, but future rows for open non-table instances (swv06–20 etc.) would silently lose provenance. Fix: perform the merge regardless of whether a table entry exists.
- **[P2] N3 — `/api/race` silently ignores partially-unknown rules.** `webapp/main.py` filters `req.rules` to valid names and returns 400 only when *all* are invalid: `{"rules": ["spt", "nonsense"]}` → 200 running only SPT (verified), whereas round-1 code rejected any unknown rule. Prefer 400 that names the invalid entries (the code already has them). The committed tests only cover the all-invalid case.
- **[P2] N4 — committed leaderboard rows have a self-inconsistent `git_commit`.** All 24 regenerated rows record `git_commit = fc8377c…` but contain fields that only the `bad4956` code produces (`cross_check_fields`, the new lock sha256). A replay at the recorded commit cannot reproduce them. Regenerate `results/leaderboard.jsonl` at HEAD (and going forward, re-run `record_baseline.py` after dependency/schema changes before committing rows).
- **[P2] N5 — `requirements.lock` has no `--hash` pins.** The lock is now version-complete and consumed by the Docker build, but `pip install -r requirements.lock` runs without `--require-hashes`, so byte-level integrity of fetched wheels is not verified — the very mechanism the project's own docs/research/05 §2.3 recommends. Version pins + per-row lock sha256 are acceptable for the artifact; hash pins remain the open hardening step.
- **[P2] N6 — `solve_with_policy` records `seed` but never wires it in.** `rl_policy.py` puts `seed` into `SolverResult.params` while `generate_schedule` receives `seed=None` and the policy contract has no rng parameter — a reader could believe external seeding works when the policy's own constructor seeding is what matters. Either document that `seed` is provenance-only or remove it. (Cosmetic sibling: `dispatch.RuleName` is still annotated `str` although callables are now accepted.)
- **[P2] C1 — carried over from round 1 §4.3 (not a numbered finding there): breakdown-condition windows are still not pinned in the artifact.** `achieved_unavailability` is `None` in all 126 records of the regenerated `results/ood_eval.json` and the realized windows (or their hash) are still not recorded, so the perturbed problem definition for breakdown conditions remains implicit (re-derivable from code + seed, verified deterministic, but not self-contained). Suggested: persist a per-record `unavailability_sha256` (and the achieved fraction) in `EvalRecord`.

## 5. Verdict

All 14 round-1 findings are resolved with evidence; the fix set is correct, tested (57 → 71 tests), lint-clean, and CI-green including the repaired Docker job. Seven new/residual P2 items are recorded above; none blocks the phase.

VERDICT R2: 0 P0, 0 P1, 7 P2 — all 14 round-1 findings RESOLVED
