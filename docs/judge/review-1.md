# Judge Review #1 — JSSP Workbench (full-repository scientific review)

- **Judge:** independent review agent (review-only; no source files modified)
- **Date:** 2026-11-29
- **Repo:** `I:\zcode\.zcode\workspace\791a3c53-0cc4-4885-a2ec-0c24220a71b0` (HEAD `fc8377c`, history `cea7f9a..9c0250c`)
- **Scope:** solvers, validator, perturbations, evaluation statistics, data provenance, reproducibility, web app, tests, docs — against the IISE 2027 / WSC 2027 / JOSS launch bar.

---

## 1. Test-suite outcome

```
.venv/Scripts/python -m pytest -q
--> 57 passed, 0 failed, exit code 0
    (3 benign deprecation warnings: starlette/httpx, imageio v2/v3, imageio fps)
```

All tests pass, including the `slow` CP-SAT optimality proofs (ft06 = 55 OPTIMAL, la01 = 666 OPTIMAL, split-instance end-to-end, breakdown feasibility). Lint config present (`ruff`, line-length 100); caches clean.

## 2. Independent verification performed by this judge

Beyond reading all source, docs, and artifacts, the following checks were executed against the repo venv (scripts kept outside the repo):

1. **Zero-duration sweep (P0 reproduction).** Loaded all **162 bundled instances** via `job_shop_lib` and ran `generate_schedule` for `{spt, mwkr} x {giffler-thompson, non-delay}`. Result: **crashes on orb07** (both rules, G&T only): `ValueError: min() iterable argument is empty`. orb07 confirmed to carry exactly one zero-duration op (`(job 9, op 9) = 0`); non-delay SGS on orb07 works (spt=504, mwkr=483, optimum 397).
2. **CP-SAT on orb07** also crashes with the same error, because `CPSATSolver.solve` builds its UB via `generate_schedule` (cp_sat.py:55-57).
3. **Web API reachability of the crash.** Uploading orb07 in Taillard pairs format to `/api/race` raises the unhandled `ValueError` from dispatch.py:135 (500 under a real server).
4. **Statistics artifact recomputation.** Recomputed paired deltas from `results/ood_eval.json` (126 records, 6 instances x 7 conditions x 3 solvers) and compared against `results/ood_summary.md`: all 18 `median_delta` values are wrong (see F2); p-values/effect sizes reproduce; all CP-SAT rows are `OPTIMAL` and equal the known optima (ft06 55, la01 666, la02 655, la03 597, la04 590, la05 593) with sub-1.1s wall times.
5. **BKS verification against the live upstream source.** Fetched Taillard `best_lb_up.txt` (archived capture 2025-06-12, 104,559 B): ta01–ta10 are **single values** (1231, 1244, 1218, 1175, 1224; 1238, 1227, 1217, 1274, 1241) = LB = UB = **proven optimal** (header: "Update 27.1.99 including Brinkkoetter's optimal solutions"), and the file header cites "17.06.2013 ... Nagata and Ono". Values in `bks.py` match exactly; the `is_optimal=False` flags do not (see F3). Also verified `job_shop_lib` native metadata for ta01/ta07/swv01/swv03 carries `optimum == lower_bound == upper_bound` (i.e., proven optimal), which the table's `False` flag contradicts.
6. **Cross-check hole demonstration.** `bks_for("yn2", {"upper_bound": 99999, "lower_bound": 870, "optimum": None})` and `bks_for("ft06", {"upper_bound": 99999})` do **not** raise and return `cross_checked=True` (see F4).
7. **Leaderboard artifact inspection.** 24 rows (ft06, la01–05, abz5, abz6 x {spt, mwkr, cp-sat}); git commit recorded; **zero rows carry a Docker image digest**; gaps recomputed and correct (e.g., SPT ft06 94 → +70.9091%).

---

## 3. Findings

### [P0] F1 — Giffler–Thompson SGS crashes on any zero-duration operation; both solvers are unusable on orb07 (bundled classical instance)

**Where:** `src/jssp_workbench/solvers/dispatch.py:125-135` (conflict-set construction), propagating to `src/jssp_workbench/solvers/cp_sat.py:55-57` (UB schedule) and `src/jssp_workbench/webapp/main.py:107` (`/api/race`).

**Evidence (reproduced):** In G&T, the conflict set is `{o on m* : EST(o) < EC*}`. When the argmin-EC operation has duration 0, `EST == EC*`, so the argmin itself is excluded; if no other operation on that machine starts strictly earlier, the conflict set is empty and `select(conflict)` → `min()` raises `ValueError: min() iterable argument is empty`. Reproduced for SPT and MWKR on `load_native("orb07")`; a full sweep over all 162 bundled instances crashes **only** orb07 G&T. CP-SAT on orb07 crashes identically (its UB comes from the same code path), and the crash escapes the public web API as an unhandled 500 when orb07 is uploaded in Taillard pairs format (which `parse_taillard` accepts). The zero-duration quirk is explicitly acknowledged in-repo (`instance_io.py:122-124`, `perturbations.py:46-47`), and orb07 is part of the 82-instance OR-Library file the repo ingests and re-verification targets.

**Why P0:** the repo's stated selling point is "deterministic rule implementations with specified tie-breaking" and G&T as the *default* SGS (dispatch.py:14, docs/research/04 §1.2/Actionable summary). A functional claim not supported by the code on a legitimate classical benchmark instance is a blocker by the phase rubric. Published artifacts avoid orb07, so existing numbers stand — but the shipped solvers fail on input the repo itself declares legal.

**Suggested fix:** include the argmin-EC operation in the conflict set when its EC equals the global min and its duration is 0 — e.g.

```python
conflict = [c for c in candidates
            if c.machine_id == best.machine_id and (c.est < ec_min or c is best)]
```

(or `conflict = conflict or [best]`), plus a regression test running all four `{spt, mwkr} x {G&T, non-delay}` configs on orb07 end-to-end, and a webapp test uploading orb07.

### [P1] F2 — `median_delta` in the published Wilcoxon table is not the median; all 18 rows in `results/ood_summary.md` misreport it

**Where:** `src/jssp_workbench/evaluation.py:214` — `med = float(sorted(deltas)[len(deltas) // 2])`.

**Evidence (recomputed from `results/ood_eval.json`):** two defects: (a) for even-length lists this selects the upper-middle element instead of the average of the two middle elements; (b) the median is taken over all deltas *including exact zeros*, while the table's `n` counts only nonzeros. Verified: every one of the 18 rows in `results/ood_summary.md:33-52` disagrees with the true median of its paired deltas; some substantially — spt breakdown-0.05 reports 0.14408 vs true 0.11715 (+23%), cp-sat breakdown-0.07 reports 0.29983 vs true 0.27302, spt util-m0-1.2 reports 0.01137 vs true 0.00569 (~2x). A reviewer recomputing from the committed JSON will find 18/18 mismatches in a table whose column is literally labeled `median_delta`.

**Suggested fix:** use `statistics.median(deltas)` (and document the zero-delta convention), then regenerate `results/ood_summary.md`/`ood_eval.json`. Note this borders on P0; it stays P1 because means, p-values, and effect sizes reproduce correctly and no claim leans on the medians.

### [P1] F3 — BKS table marks proven-optimal instances as not optimal (ta01–ta10, swv01–05), contradicting the project's own verified sources

**Where:** `src/jssp_workbench/bks.py:41-45` (swv01–05) and `bks.py:49-58` (ta01–ta10), vs `docs/research/01-data-sources.md` §4 (ta01–ta10 "Status on page: LB=UB"; swv01–05 "Opt.") and Taillard's `best_lb_up.txt` (fetched during this review: single values = LB = UB for ta01–10, header crediting Brinkkötter's *optimal* solutions). `job_shop_lib` native metadata agrees (`optimum == lower_bound == upper_bound`, verified for ta01, ta07, swv01, swv03).

**Impact:** the *values* are correct, so published gaps are unaffected today; but `is_optimal` drives reference selection in `gap_to_bks_pct` (`bks.py:117-121`: non-optimal + lower_bound ⇒ gap vs LB). If a lower bound is ever registered for these entries, gap semantics will silently switch from the UB (the actual BKS) to the LB. It also produces self-contradictory leaderboard rows (table `is_optimal: false` next to native metadata `optimum: 1231`).

**Suggested fix:** set `is_optimal=True` for ta01–ta10 and swv01–05; add a consistency test asserting `is_optimal is True` whenever native metadata carries `optimum == upper_bound` and the table has an entry.

### [P1] F4 — BKS "cross-check" is far weaker than documented; `cross_checked=True` is misleading for open/UB-only entries

**Where:** docstring claim `src/jssp_workbench/bks.py:9-11` ("a mismatch is a data-quality incident"); implementation `bks.py:78-98`.

**Evidence (demonstrated):** the raise only fires in one narrow pattern (table entry with `is_optimal=True`, native metadata carrying *both* `optimum` and `upper_bound`, `optimum != best`, *and* `upper_bound != best`). Demonstrated holes: an absurd `upper_bound=99999` on open instance yn2 → no raise, `cross_checked=True`; a wrong `upper_bound` on ft06 with `optimum` absent → no raise, `cross_checked=True`. Any UB mismatch on the 10+ non-optimal table entries is silently accepted while the flag asserts verification happened.

**Suggested fix:** compare every present native field (`optimum`, `upper_bound`, `lower_bound`) against the table whenever a table entry exists; raise (or set `cross_check_mismatch` and `cross_checked=False`) on any disagreement; update the docstring to describe what is actually enforced.

### [P1] F5 — Reproducibility pinning chain has gaps the README overclaims

**Where:** `README.md:41-43`; `Dockerfile:6,11,13`; `requirements.lock`; `.github/workflows/ci.yml:24-39`; `src/jssp_workbench/leaderboard.py:80,105-106`; `scripts/record_baseline.py:40,43`; `results/leaderboard.jsonl`.

**Evidence:** (a) README claims "a lock snapshot of the full environment ships with every leaderboard row" — `LeaderboardRecord` stores only four package version strings; the lock is not embedded, hashed, or referenced by any row. (b) The Dockerfile pins the base image by digest (good) but installs via `pip install .` from pyproject, so *transitive* dependencies (protobuf, numpy, absl-py, pillow, …) resolve at build time; `requirements.lock` — which pins them but has **no hashes** and even contains an editable `-e git+https://github.com/kiarashpeiro/jssp-workbench.git@…` line — is consumed by neither the Dockerfile nor CI. (c) `make_record` accepts `docker_image_digest`, but `record_baseline.py` never passes it and **0/24 rows** in `results/leaderboard.jsonl` contain a digest; CI builds the image but never pushes or exports its digest. The project's own research note (docs/research/05 §2.3, Actionable summary) prescribes a *hashed* lockfile consumed with `pip install --require-hashes` — the implementation doesn't follow it.

**Why it matters:** "pinned, Docker-reproducible leaderboard" is the headline claim for WSC/JOSS; today a byte-identical image rebuild is not guaranteed (floating transitives) and rows cannot be tied to an image.

**Suggested fix:** generate a hashed lock (`pip-compile --generate-hashes` or `uv export --hashes`), have the Dockerfile install it with `--require-hashes`; record `requirements.lock` sha256 + built image digest in every leaderboard row; add a CI step that exports the image digest; drop or resolve the `-e git+…` editable line.

### [P1] F6 — 18 uncorrected one-sample Wilcoxon tests at n = 4–6, against the project's own statistical protocol

**Where:** `src/jssp_workbench/evaluation.py:246-261` (`condition_comparison_table`), `results/ood_summary.md:31-52`.

**Evidence:** the harness runs one Wilcoxon per (solver x condition) pair — 18 tests on 4–6 paired observations — with no multiplicity correction and no statement of the small-n limitation. The repo's own research doc (docs/research/04 §4) prescribes Demšar (2006) practice — Friedman + Holm/Nemenyi-corrected post-hocs — and cites Agarwal et al. (2021) on the few-seed regime. The prose in `ood_summary.md` is commendably restrained (no "significant" language), but the bare p = 0.03125 column at n = 6 is exactly what IISE/WSC reviewers flag.

**Suggested fix:** add Holm-adjusted p-values (or a Friedman omnibus + post-hoc) to `condition_comparison_table`, and add one sentence to `ood_summary.md` stating n and the correction applied (or explicitly labeling results as exploratory).

### [P1] F7 — README status table and dispatch-rule attribution do not match reality

**Where:** `README.md:20-31` (feature table), `README.md:25`.

**Evidence:** implemented and fully tested features are listed as "in progress"/"planned": Taillard parser (done, 13 tests), 3-way verification (partially done — see P2-6), CP-SAT solver (done), independent validator (done), OOD perturbations (done, committed artifact), animated Gantt (done), FastAPI app (done, tested). Separately, "Dispatch rules: SPT, MWKR **(via `job_shop_lib`)**" is factually wrong: SPT/MWKR/G&T/non-delay are implemented from scratch in `src/jssp_workbench/solvers/dispatch.py`; `job_shop_lib` is used for instance loading and Gantt rendering only. (Ironically, the from-scratch implementation with explicit tie-breaking is one of the project's claimed differentiators — docs/research/04 §5 — so the misattribution undersells the work *and* misdescribes the provenance of the numbers.)

**Why P1:** JOSS's reviewer checklist explicitly verifies "functional claims"; a README that misstates both feature status and implementation provenance fails that check today, even though the direction of error is conservative.

**Suggested fix:** update the status column (✅ done / 🚧 for RL plugin and Docker-digest recording), correct the attribution line, and state that dispatch rules are first-party implementations validated against `job_shop_lib` reference results where applicable.

### [P1] F8 — CP-SAT's final independent verification omits the unavailability windows it solved with

**Where:** `src/jssp_workbench/solvers/cp_sat.py:136` (`assert_valid(instance, ops)` — no `unavailability=unavailability`), vs `src/jssp_workbench/solvers/dispatch.py:150-151` (dispatch does pass windows) and `src/jssp_workbench/validation.py:4-6` ("Every solver in this repo must pass `assert_valid` before its result is reported").

**Evidence:** for breakdown conditions the CP-SAT result's internal guarantee rests solely on correct model construction (fixed downtime intervals added to `NoOverlap`, cp_sat.py:92-100). The external test (`tests/test_ood.py:106-115`) does validate windows, and the model does enforce them, so **no wrong results today** — but this is precisely the failure mode that existed in `job_shop_lib` 1.7.2 itself (unsorted-breakdown calculator, fixed in 1.7.2 per docs/research/02 §6), and the stated "independent verification before anything downstream trusts this solution" is not actually independent-complete for the perturbed problem.

**Suggested fix:** one line — `assert_valid(instance, ops, unavailability=unavailability)` — plus a fault-injection test (mutate a window and confirm the validator catches a solution that fits the mutated model).

### [P2] F9 — `split_machines` docstring contradicts the code; alternation branch is dead code

**Where:** `src/jssp_workbench/perturbations.py:86-88` ("Jobs holding more than one operation on a split machine alternate between the two (and are rejected only when …)") vs the unconditional pre-check at `perturbations.py:95-104` (raises for any `count > 1`), making the `counter`/`k % 2` alternation at `perturbations.py:109-122` unreachable. Fix the docstring (or implement the documented behavior); no functional impact on valid inputs.

### [P2] F10 — `/api/race` 500s when no solver runs; no upload-size guard

**Where:** `src/jssp_workbench/webapp/main.py:104-115`. `rules=[]` with `with_cp_sat=False` leaves `results` empty and `min(results, …)` (main.py:115) raises `ValueError` → 500. Also, uploads are unbounded (a 500x500 instance would run CP-SAT for up to 600 s). Suggested fix: validate that at least one solver will run (400 otherwise), and cap `jobs*machines` for uploads (415/422 or 400 with a clear message).

### [P2] F11 — Research doc 02 misstates ta01's size

**Where:** `docs/research/02-job-shop-lib.md:454` — comment `ta01 … # Taillard 20x20`; ta01 is 15x15 (verified live against the bundled instance and docs/research/01 §3.2). Fix the comment; worth doing because research/02 is positioned as the "verified" API reference.

### [P2] F12 — `file_sha256` is dead code; downloaded data carries no pinned checksum

**Where:** `src/jssp_workbench/instance_io.py:335-336` (defined, never used); `fetch_url` (instance_io.py:315-326) caches `jobshop1.txt`/`jobshop2.txt` with no integrity pin. A committed sha256 (or `matrix_hash` digests per instance, which the code already can produce) would harden provenance; otherwise delete the unused helper.

### [P2] F13 — Utilization-scaling rounding rule (banker's rounding) is undocumented

**Where:** `src/jssp_workbench/perturbations.py:58` (`int(round(d * scale))` — round-half-to-even). Deterministic, but e.g. `round(2.5)=2`, `round(3.5)=4` and `d=5, scale=1.1 → 5.5000000000000009 → 6` means some durations do not move under 1.1x. A seeded protocol paper must state its rounding rule; add one sentence to the module docstring / research doc 04 protocol description (and consider `floor(d*scale + 0.5)` for the more conventional round-half-up).

### [P2] F14 — "3-way data verification" is only enforced by two spot tests, not at load time

**Where:** `src/jssp_workbench/instance_io.py:1-26` (module docstring describing three verification legs); `load_jobshop1` (instance_io.py:329-332) is never called outside tests, `JJVH_ARCHIVE`/`TAILLARD_BKS` (bks.py:16-17) are never fetched programmatically, and the OR-Library-vs-native matrix comparison exists only for ft06/la01 in `tests/test_instance_io.py:51-64`. The README honestly labels this "in progress", but the module docstring reads as an enforced process. Suggested fix: either add a `--verify` CLI that runs the three-way comparison across all 82 OR-Library instances (cheap: parse + matrix_hash) or soften the docstring.

---

## 4. Review-focus summary

1. **Solver correctness** — SPT/MWKR tie-break keys match the documented spec exactly (dispatch.py:49-55 vs research doc 04 Actionable summary); non-delay is a correct implementation; G&T is literature-exact **except** for the zero-duration conflict-set bug (F1, P0), which also takes down CP-SAT (via UB) and the race API. CP-SAT model itself is sound: interval vars with `start+size==end`, per-machine `NoOverlap`, job precedences, makespan in `[LB, UB]` with valid LB (job sums / machine loads remain lower bounds under downtime) and a feasible-schedule UB; UB-based start/end domains do not cut off the optimum. Generalized (machine-split) instances are handled correctly (ops-per-job decoupled from machine count everywhere, covered by tests).
2. **Validator independence** — genuinely independent (no `job_shop_lib` import), checks completeness, duplicates, machine/duration correctness, nonneg starts, intra-job precedence, no-overlap (adjacent-pair sweep), and unavailability overlap; used by both solvers and the web app before rendering. One gap: CP-SAT passes it without windows (F8).
3. **Perturbation science** — utilization scaling (deterministic, subset-capable, zero-durations preserved; rounding rule undocumented F13); machine-split is seeded, structure-validating (pre-check + `validate()` on the enlarged machine set), work-preserving, and defensible as a structural-shift probe (research doc 04 §3.2 explicitly claims this isolation as a novelty); breakdown windows are integer-safe, disjoint, sorted, terminate, and hit the calibrated budget exactly — but the realized windows/achieved fraction are not persisted in artifacts (F2's sibling, F5-adjacent; recorded under F2/F5). Protocols map cleanly onto research doc 04 §3.
4. **Evaluation statistics** — pairing is per base instance and correct; Wilcoxon usage (two-sided, `zero_method="wilcox"`) and the Kerby rank-biserial with average ranks are correct (zeros consistently excluded); no unit-of-analysis inflation. Defects: median mislabeled/wrong (F2), no multiplicity correction at n=4–6 (F6). Claim language in `ood_summary.md` is otherwise supported by the artifact (means/p/effects reproduce; CP-SAT rows all OPTIMAL at known optima).
5. **Data provenance** — parsers verified: OR-Library jobs-first header + token-stream wrapping (round-trip and 82-instance cached-file test pass), Taillard native 6-int header with 1-based machines and pairs 5-int variant (cross-validated against `job_shop_lib.from_taillard_file`), orb07 zero-duration accepted structurally. BKS values all verified against upstream; flags wrong for ta01–10/swv01–05 (F3) and the cross-check is weaker than its docstring (F4). `jobshop1.txt` is git-ignored (not redistributed) and OR-Library is MIT; attribution is present and accurate throughout docs/research/01.
6. **Reproducibility** — commits are clean and per-phase; records are self-describing (schema v1, versions, params, environment, git commit, matrix hash); CP-SAT artifacts run w=1/seed=1 (deterministic). Gaps: unhashed/unused lockfile, floating transitives in the image, no digest in rows or CI (F5).
7. **Web app** — parse-then-solve flow validates inputs (parsers call `validate()`); `/api/gantt` validates the schedule before rendering (correct order); uploads route correctly between Taillard/jobshop1 formats. Bugs: orb07 crash reachable (F1); empty-selection 500 and no size cap (F10).
8. **Tests** — 57 tests, well-targeted (validator negatives, seed determinism, split regression, breakdown feasibility, statistics sanity, BKS cross-check raise). Gaps: no orb07 dispatch/CP-SAT regression (would have caught F1); no test that `median_delta` equals the sample median (would have caught F2); BKS flag consistency untested (F3).
9. **Docs honesty** — research notes are exceptionally well-sourced and were spot-verified against live upstream (Taillard bounds file, instance sizes, format details all check out, with one size typo F11). README/WORKFLOW are honest about the judge-gate process and RL-plugin absence, but the feature-status table, the dispatch-rule attribution (F7), and the lock-snapshot claim (F5) do not match reality and must be corrected before the artifact is shown to reviewers.

**Positives worth keeping:** independent validator as a hard gate on every solver output; provenance-first leaderboard schema; genuinely independent from-scratch G&T with explicit tie-breaking; disciplined pinned deps + digest-pinned base image; outstanding research documentation with per-value BKS provenance; CP-SAT artifacts that actually prove optimality rather than reporting incumbent solutions.

---

## 5. Verdict

VERDICT: 1 P0, 8 P1, 6 P2
