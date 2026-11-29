# Research 03 — Google OR-Tools CP-SAT for Job Shop Scheduling (JSSP)

*JSSP Workbench — research note. Compiled 2026-11-29. All facts verified against primary sources (PyPI, OR-Tools docs + source, sat_parameters.proto, JSPLib, MDPI/Hexaly benchmark paper).*

---

## 1. Version status and pinning guidance

**Current stable release (PyPI): `ortools 9.15.6755`, published 2026-01-14.** A pre-release `10.0.0rc1` was published 2026-11-25.

Release history (from the [PyPI release history](https://pypi.org/project/ortools/#history)):

| Version | Date | Note |
|---|---|---|
| 10.0.0rc1 | 2026-11-25 | pre-release |
| **9.15.6755** | **2026-01-14** | **current stable** |
| 9.14.6206 | 2025-06-19 | |
| 9.13.4784 | 2025-06-06 | |
| **9.12.4544** | **2025-02-17** | **our current local pin** |
| 9.11.4210 | 2024-09-16 | |

Python compatibility (v9.15): `Requires-Python >=3.9`; wheels for CPython 3.9–3.14 (3.14 support *added* in 9.15 per the [v9.15 release notes](https://github.com/google/or-tools/releases/tag/v9.15), which also state "Dropped support for Python 3.8; minimum version is now 3.9"). Free-threaded 3.13/3.14 wheel builds exist.

**Assessment of our `ortools==9.12.4544` pin:** it is **not current** — it is ~21 months old and three stable releases behind (9.13, 9.14, 9.15). The Python API we will use (snake_case `new_interval_var`, `add_no_overlap`, `minimize`, `solver.parameters.*`) is identical across 9.12–9.15, so 9.12 works, but CP-SAT received substantial scheduling performance work between 9.12 and 9.15 (v9.15 notes: "Improved scheduling cuts and memory management", "Improvements to the `no_overlap_2d` constraint (presolve, propagation, and cuts)", "Detect, store and use precedences in presolve, propagation, and cuts", "Improve shared tree workers and clause sharing", plus multiple heuristic fixes). For a benchmark hub, **pin `ortools==9.15.6755`** (exact version, not `>=9.15`) and record it in every result file; CP-SAT results are not comparable across versions.

Known issues in 9.15.6755 worth knowing (from the v9.15 release notes "Known issues" section):
- `solver.status_name()` raises `TypeError: 'ortools.sat.python.cp_model_helper.CpSolverStatus' object is not callable` ([or-tools#4985](https://github.com/google/or-tools/issues/4985)) — prefer explicit `cp_model.OPTIMAL` / `cp_model.FEASIBLE` comparisons in the harness.
- `CpSolver.Solve()` callback breaking argument change ([or-tools#4988](https://github.com/google/or-tools/issues/4988)).

Sources: [PyPI ortools](https://pypi.org/project/ortools/), [OR-Tools release notes index](https://developers.google.com/optimization/support/release_notes), [v9.15 GitHub release](https://github.com/google/or-tools/releases/tag/v9.15), [install docs](https://developers.google.com/optimization/install).

---

## 2. The canonical CP-SAT job shop model

Canonical sources:
- Docs tutorial: [The Job Shop Problem — developers.google.com/optimization/scheduling/job_shop](https://developers.google.com/optimization/scheduling/job_shop) (3-job/3-machine example, prints `Optimal Schedule Length: 11`)
- Repo example: [`examples/python/jobshop_ft06_sat.py`](https://github.com/google/or-tools/blob/stable/examples/python/jobshop_ft06_sat.py) (ft06, optimal makespan 55)

The model has exactly four ingredients:

1. **Interval variables.** One per operation. `model.new_interval_var(start, size, end, name)` internally posts `start + size == end` (from the [cp_model.py source](https://github.com/google/or-tools/blob/stable/ortools/sat/python/cp_model.py): *"Internally, it ensures that `start + size == end`"*). When the duration is a constant you can skip the end variable with `model.new_fixed_size_interval_var(start, fixed_size, name)` (which creates the interval with `end = start + size`); optional (presence-literal) variants are `new_optional_interval_var` / `new_optional_fixed_size_interval_var`. Docs example (verbatim):

```python
for job_id, job in enumerate(jobs_data):
    for task_id, task in enumerate(job):
        machine, duration = task
        suffix = f"_{job_id}_{task_id}"
        start_var = model.new_int_var(0, horizon, "start" + suffix)
        end_var = model.new_int_var(0, horizon, "end" + suffix)
        interval_var = model.new_interval_var(
            start_var, duration, end_var, "interval" + suffix
        )
        all_tasks[job_id, task_id] = task_type(
            start=start_var, end=end_var, interval=interval_var
        )
        machine_to_intervals[machine].append(interval_var)
```

2. **NoOverlap per machine** (the disjunctive constraint — operations on the same machine may not overlap). From the docs:

```python
# Create and add disjunctive constraints.
for machine in all_machines:
    model.add_no_overlap(machine_to_intervals[machine])
```

3. **Precedences within a job.** The docs post `next.start >= prev.end` via the generic `add`:

```python
# Precedences inside a job.
for job_id, job in enumerate(jobs_data):
    for task_id in range(len(job) - 1):
        model.add(
            all_tasks[job_id, task_id + 1].start >= all_tasks[job_id, task_id].end
        )
```

   Equivalent without end variables: `model.add(starts[t] + durations[t] <= starts[t + 1])`.

4. **Makespan objective.** A `makespan` variable tied to the last operation end of every job with `add_max_equality`, then `minimize`:

```python
# Makespan objective.
obj_var = model.new_int_var(0, horizon, "makespan")
model.add_max_equality(
    obj_var,
    [all_tasks[job_id, len(job) - 1].end for job_id, job in enumerate(jobs_data)],
)
model.minimize(obj_var)
```

The **horizon** in both official examples is `sum` of all processing times (a safe upper bound; JSPLib notes that scheduling everything serially gives this bound — very loose but always valid).

**API naming (important):** current docs and source use **snake_case** (`new_int_var`, `new_interval_var`, `new_fixed_size_interval_var`, `add_no_overlap`, `add_max_equality`, `minimize`, `solve`, `value`, `objective_value`, `best_objective_bound`, `wall_time`). The old CamelCase names (`NewIntervalVar`, `NewFixedSizeIntervalVar`, `AddNoOverlap`, `Minimize`, `solver.Solve`, `solver.Value`, `solver.ObjectiveValue`, `solver.BestObjectiveBound`, `solver.WallTime`) **still work** in 9.15 — `CpModel._add_pre_pep8_methods()` auto-generates them as deprecated aliases, and `CpSolver` carries explicit `@deprecated` CamelCase methods — but new harness code should be snake_case. Status constants are module-level and stable: `cp_model.OPTIMAL`, `cp_model.FEASIBLE`, `cp_model.INFEASIBLE`, `cp_model.UNKNOWN`, `cp_model.MODEL_INVALID`.

The docs solve call is parameter-free (`status = solver.solve(model)`); `jobshop_ft06_sat.py` adds `solver.parameters.log_search_progress = True`. For benchmarking we parameterize explicitly (next section). Note the ft06 example checks only `status == cp_model.OPTIMAL` because ft06 always proves optimality; a benchmark harness must also handle `FEASIBLE`/`UNKNOWN`.

---

## 3. Solver parameters for benchmarking and result extraction

All parameters below are fields of the `SatParameters` proto documented in [`ortools/sat/sat_parameters.proto`](https://github.com/google/or-tools/blob/stable/ortools/sat/sat_parameters.proto) (set via `solver.parameters.<field>`):

| Parameter | Default | Doc summary |
|---|---|---|
| `max_time_in_seconds` | `inf` | "Maximum time allowed in seconds to solve a problem"; counter starts at the beginning of `Solve()`. |
| `max_deterministic_time` | `inf` | "Maximum time allowed in deterministic time"; unit meant to correlate with real seconds, but machine-independent. |
| `num_workers` (206) / `num_search_workers` (deprecated name, 100) | `0` | "A value of 0 means the solver will try to use all cores on the machine." |
| `random_seed` | `1` | "The solver's RNG is reseeded from this value each solve, so changing it changes the solver's choices. Useful for robust benchmarking since runtimes can vary." |
| `log_search_progress` | `false` | "Whether the solver should log the search progress" — master switch for all logging. |
| `interleave_search` (experimental) | `false` | Interleaves all major search strategies among `num_workers` in batches; "the search is deterministic regardless of worker count". |
| `use_lns_only` | `false` | Run only incomplete (LNS) subsolvers; "needs to be combined with a time limit, as the incomplete subsolvers do not know when to stop". |

Recommended harness configuration (600 s limit mirrors the JSPLib standardized benchmark and the MDPI 2026 study):

```python
solver = cp_model.CpSolver()
solver.parameters.max_time_in_seconds = 600.0   # wall-clock budget
solver.parameters.num_workers = 8               # CP-SAT docs/practice: >=8 workers recommended
solver.parameters.random_seed = 42              # default 1; fix it, record it
solver.parameters.log_search_progress = True    # per-solve log (console / callback)
status = solver.solve(model)
```

**Extracting results** (all verified in `cp_model.py`):

- `status` — return of `solver.solve(model)`; compare against `cp_model.OPTIMAL` (proven optimal), `cp_model.FEASIBLE` (solution found, optimality not proven), `cp_model.INFEASIBLE`, `cp_model.UNKNOWN` (no solution before the limit). Docs: [CpSolverStatus](https://developers.google.com/optimization/cp/cp_solver).
- `solver.objective_value` — quality of the best solution found (the makespan for minimization).
- `solver.best_objective_bound` — *"Returns the best lower (upper) bound found when min(max)imizing"* — i.e. the proven lower bound on the makespan when minimizing. This is the number for gap computation.
- `solver.wall_time` / `solver.user_time` — seconds since solver creation (wall time is the standard benchmark metric; MDPI and JSPLib both use wall-clock budgets).
- `solver.deterministic_time` — machine-independent work measure; use for cross-machine comparisons.
- `solver.num_conflicts`, `solver.num_branches`, `solver.num_booleans` — search statistics (the docs example prints conflicts/branches/wall time).
- `solver.solve_log` — full solver log as a string, requires `solver.parameters.log_to_response = True` in addition to `log_search_progress`.
- `solver.value(var)` / `solver.values(...)` — extract start times for schedule reconstruction.

**Gap computation:**

```python
if status == cp_model.FEASIBLE:
    gap = (solver.objective_value - solver.best_objective_bound) / solver.objective_value
elif status == cp_model.OPTIMAL:
    gap = 0.0
```

Guard: with `UNKNOWN` (and no solution), `objective_value` is not meaningful — never read it without a status check. For comparisons against literature, also compute a **BKS gap** using published bounds (section 4), because `best_objective_bound` is the engine's internal bound and can be weaker than the best published lower bound.

---

## 4. Performance on Taillard and related JSSP benchmarks

### 4.1 Size clarification (important for the workbench)

Taillard's classic **job shop** sets ([taillard's page](https://mistic.heig-vd.ch/taillard/problemes.dir/ordonnancement.dir/ordonnancement.html), [EJOR 1993](https://doi.org/10.1016/0377-2217(93)90192-H)) are: **15×15, 20×15, 20×20, 30×15, 30×20, 50×15, 50×20, 100×20** (10 instances each, `ta01`–`ta80`; JSPLib appends `js` to the names). Sizes like 10×10, 20×5, 20×10, 30×10, 50×10, 100×10 belong to **other classic JSSP families** (the sizes in that mix are also the Taillard *flow shop* sets — do not confuse them). Size-to-family map for the harness (all available in JSPLib in JSON or standard text format):

| Size | Instances (JSSP) | Best-known status (JSPLib) |
|---|---|---|
| 6×6 | ft06 | closed, toy (<1 min) |
| 10×5 | la01–la05 | closed, toy |
| 10×10 | ft10 (mt10), abz5, abz6, orb01–orb10, la16–la20 | closed, toy |
| 15×15 | ta01–ta10, la36–la40 | closed, toy/easy |
| 20×5 | ft20, la11–la15 | closed, toy |
| 20×10 | la26–la30, swv01–swv05 | closed, toy/easy/medium |
| 20×15 | ta11–ta20, abz7–abz9 | closed |
| 20×20 | ta21–ta30, yn1–yn4 | ta30 open; yn all hard but closed |
| 30×10 | la31–la35 | closed, toy |
| 30×15 | ta31–ta40 | ta32, ta40 open |
| 30×20 | ta41–ta50 | only ta45 closed (by CP-SAT!); rest open |
| 50×10 | swv11–swv20 | mostly closed |
| 50×15 | ta51–ta60 | closed, all toy |
| 50×20 | ta61–ta70 | closed |
| 100×20 | ta71–ta80 | closed, all toy |
| 100×10 | tai_100_10_1–10 (Da Col–Teppan) | closed, toy |

### 4.2 What is proven optimal, and how fast

From [JSPLib](https://scheduleopt.github.io/benchmarks/jsplib) (difficulty classes: toy = proven optimal <1 min by some reference engine, easy <10 min, medium <1 h, hard >1 h, open = no proof):

- **All rectangular Taillard sizes (15×15, 20×15, 50×15, 50×20, 100×20) are closed — and mostly "toy".** Even all ten 100×20 instances (ta71–ta80) are proven optimal in under a minute by a reference engine. Counter-intuitively, **large rectangular instances are easy**.
- **Square-ish instances (n/m ≈ 1) are the hard ones**: 20×20 (ta30 open, BKS gap [1562, 1584]), 30×15 (ta32 [1774, 1783], ta40 [1658, 1669] open), 30×20 (9 of 10 open; only ta45js closed, **proven by CP-SAT in <10 min** per JSPLib). This matches the Streeter–Smith "big valley" phase-transition analysis (hardest at n/m ≈ 1) cited by JSPLib, and the MDPI 2026 paper's conclusion that "square instances [are] confirmed as the hardest case".
- ft10 (10×10, optimum 930) — famous for resisting solution for 26 years — is now "toy" (<1 min for reference engines).

### 4.3 CP-SAT-specific numbers

**JSPLib standardized engine benchmark** (600 s, Windows i7 4-core 3 GHz, 32 GB; CP-SAT **v9.15.6755 with default configuration**; gap metric = geometric shifted average of `(UB-LB)/UB`):

| Family | Instances | CP-SAT solved | CP-SAT proven optimal | %opt | gap |
|---|---|---|---|---|---|
| ft | 3 | 3 | 3 | 100% | 0% |
| la | 40 | 40 | 39 | 98% | 0% |
| orb | 10 | 10 | 10 | 100% | 0% |
| abz | 5 | 5 | 2 | 40% | 3% |
| swv | 20 | 20 | 6 | 30% | 4% |
| yn | 4 | 4 | 0 | 0% | 8% |
| **ta (Taillard)** | **80** | **80** | **23** | **29%** | **3%** |
| dmu | 80 | 80 | 10 | 13% | 7% |
| All 376 | 376 | 350 | 165 | 44% | 5% |

Context from the same run: CP Optimizer proved 192/376 optimal (51%), OptalCP 223/376 (59%, gap 3%). CP-SAT failed to return *any* solution on 26 instances (mostly the huge dmu/tai ones). JSPLib also credits 4 best-known bounds to CP-SAT ("equal but faster"). Note JSPLib's caveat: "CP-SAT recommends a minimum of 8 cores and ideally 16 (due to the high number of strategies that need to be interleaved with fewer cores)" — the 4-core run under-represents CP-SAT on typical benchmark servers.

**Independent peer-reviewed comparison** — Yuraszeck, Werner & Rossit, *"A Comprehensive Benchmark of Constraint Programming Solvers for the Makespan-Minimisation Job Shop Scheduling Problem"*, [Mathematics 14(12):2179, MDPI, June 2026](https://www.mdpi.com/2227-7390/14/12/2179) ([PDF also at hexaly.com](https://www.hexaly.com/wp-content/uploads/2026/10/2026-A-Comprehensive-Benchmark-of-Constraint-Programming-Solvers-for-the-Makespan-Minimisation-Job-Shop-Scheduling-Problem.pdf)): four solvers, default parameters, uniform 600 s wall-clock, 332 instances from 9 families (6×6 up to 1000×1000). Result: **OptalCP 191 optima (57.5%, 3.55% avg gap) > CP Optimizer 166 > OR-Tools CP-SAT 144 > Hexaly 116**; Friedman + Nemenyi confirms OptalCP's gaps significantly smaller (p<0.001). Practical reading: CP-SAT is a strong, fully open-source engine that trails the scheduling-specialized commercial/academic engines on hard JSSP by roughly 10–15 pp of proof rate at a 10-minute budget.

**Expected behavior for the workbench** (CP-SAT, 600 s, 8+ workers): everything ≤ 30×15 except ta32/ta40, plus all 50×15/50×20/100×20 Taillard and all ft/la/orb → typically **proven OPTIMAL in seconds to minutes**; 20×20–30×20 squares → minutes to hours or open (report gap); tai_1000_1000 stress instances → no solution at all (see pitfalls).

---

## 5. Pitfalls

1. **Parallel search is non-deterministic.** With `num_workers > 1`, subsolvers (including incomplete LNS heuristics that only activate in multi-worker mode) race each other and synchronize on wall-clock timing. JSPLib: *"Engines are very non-deterministic (results between two runs of the same engine on the same machine differ significantly) due to parallelism. As a result, it makes no sense to consider very accurate values for average deviations or gap."* The [CP-SAT primer](https://d-krupke.github.io/cpsat-primer/parameters.html) documents that "with 2+ workers, CP-SAT starts using incomplete subsolvers, i.e., heuristics such as LNS".
2. **Making runs reproducible.** Recipe: `num_workers = 1` **and** fixed `random_seed` **and** avoid wall-clock stop criteria in favor of `max_deterministic_time` (a wall-time limit cuts the search at different points depending on machine load, reintroducing nondeterminism even with 1 worker). Pin the exact ortools version. Caveats: (a) single-worker CP-SAT is a *different engine* (no LNS subsolvers) — slower and structurally different results, so don't mix deterministic single-worker timings with multi-worker timings in one table; (b) rare engine-level nondeterminism bugs have been reported even with `num_workers=1` + seed ([or-tools#3943](https://github.com/google/or-tools/issues/3943), v9.7-era); (c) `interleave_search = True` (experimental) promises "the search is deterministic regardless of worker count" per sat_parameters.proto, but changes the performance profile — validate before relying on it. Pragmatic policy for the hub: benchmark with `num_workers = 8` and report it as a stochastic measurement (fix seed, note variance), and offer a `workers=1` deterministic mode for regression replay.
3. **Model size / scalability.** JSPLib on the 1000×1000 (10⁶ operations) stress instances: *"CP-SAT can spend its entire run in preprocessing without entering branch-and-bound"*, while CP Optimizer/OptalCP take ~1 h to a first solution. Keep automated benchmark sizes ≤ a few thousand operations (Taillard max = 100×20 = 2000 ops, fine); treat anything ≥ 10⁵ ops as out of scope for CP-SAT.
4. **Horizon and domains.** The official `horizon = sum(all durations)` is always safe but loose. Tightening the makespan variable's domain to `[lower_bound, greedy_upper_bound]` (e.g. max of job-length / machine-load as LB, a greedy schedule as UB) speeds up proving; never set an upper bound below a valid upper bound or you may cut off optima. JSPLib's relaxation analysis (job-length, machine-load, heads/tails, Carlier bounds) is a good source of cheap LBs.
5. **Bounds for gap computation.** `best_objective_bound` is the engine's internal bound — it may be weaker than the published best lower bound (e.g. ta40: engine LB may stay above the published LB 1658). For literature comparisons use BKS-based gap `(UB − BKS_LB)/UB` against [JSPLib's bks.json](https://scheduleopt.github.io/benchmarks/jsplib) / [Optimizizer](https://optimizizer.com); for engine progress tracking use the internal gap. Note CP-SAT reports exact statuses (no relative optimality tolerance by default, unlike CPO/OptalCP which JSPLib explicitly set to 0).
6. **Status handling.** Only claim optimality on `cp_model.OPTIMAL`; `FEASIBLE` means a good schedule without proof. Avoid `solver.status_name()` in 9.15.6755 (known TypeError bug, #4985). Check status before reading `objective_value` (with `UNKNOWN` it's meaningless).
7. **Deprecated CamelCase API.** Old tutorials/snippets (`NewIntervalVar`, `AddNoOverlap`, `Minimize`, `solver.Solve/Value/ObjectiveValue`) still run in 9.15 via deprecated auto-aliases, but write harness code in snake_case to match current docs and avoid future breakage.
8. **Worker-count sensitivity of performance.** CP-SAT "recommends a minimum of 8 cores and ideally 16" (JSPLib); the CP-SAT primer also notes you can sometimes *improve* performance by limiting workers to physical cores. Record `num_workers` and CPU model in every benchmark result.
9. **Version pinning.** CP-SAT results differ across ortools versions (9.15 brought scheduling cuts and propagation improvements); store `ortools.__version__` (or the pinned version) in every result record, and don't compare timings across versions.

---

## 6. Minimal working CP-SAT JSSP model (complete snippet)

Reads a jobs × machines processing-time matrix plus the per-operation machine assignment (official ft06-style data, jobs × ops ordering = machine route), solves for the optimal makespan, prints status/objective/bound/gap/wall time. Requires `pip install ortools==9.15.6755`.

```python
"""Minimal CP-SAT job shop model: jobs x machines matrix -> optimal makespan.

Data convention (same as examples/python/jobshop_ft06_sat.py in OR-Tools):
for job j, operation t runs on machines[j][t] for durations[j][t] time units.
Each job visits each machine exactly once (classic square job shop).
"""
from ortools.sat.python import cp_model


def solve_jobshop(machines, durations, time_limit_s=60.0, workers=8, seed=42):
    jobs, m = len(machines), len(machines[0])          # jobs, machines
    horizon = sum(map(sum, durations))                  # safe (loose) upper bound
    model = cp_model.CpModel()

    all_tasks = {}                                      # (job, op) -> (start, end, interval)
    machine_to_intervals = {i: [] for i in range(m)}
    for j in range(jobs):
        for t in range(m):
            start = model.new_int_var(0, horizon, f"start_{j}_{t}")
            end = model.new_int_var(0, horizon, f"end_{j}_{t}")
            interval = model.new_interval_var(          # enforces start + duration == end
                start, durations[j][t], end, f"interval_{j}_{t}"
            )
            all_tasks[(j, t)] = (start, end, interval)
            machine_to_intervals[machines[j][t]].append(interval)

    # Disjunctive (NoOverlap) constraint per machine.
    for i in range(m):
        model.add_no_overlap(machine_to_intervals[i])

    # Precedences inside each job: next start >= previous end.
    for j in range(jobs):
        for t in range(m - 1):
            model.add(all_tasks[(j, t + 1)][0] >= all_tasks[(j, t)][1])

    # Makespan objective: max over the last operation end of every job.
    makespan = model.new_int_var(0, horizon, "makespan")
    model.add_max_equality(makespan, [all_tasks[(j, m - 1)][1] for j in range(jobs)])
    model.minimize(makespan)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.num_workers = workers             # 0 = all cores
    solver.parameters.random_seed = seed                # default is 1
    solver.parameters.log_search_progress = False       # True for the full solve log
    status = solver.solve(model)

    if status == cp_model.OPTIMAL:
        gap = 0.0
    elif status == cp_model.FEASIBLE:
        gap = (solver.objective_value - solver.best_objective_bound) / solver.objective_value
    else:
        gap = None
    result = {
        "status": "OPTIMAL" if status == cp_model.OPTIMAL
                  else "FEASIBLE" if status == cp_model.FEASIBLE
                  else str(status),  # INFEASIBLE / UNKNOWN (avoid status_name(): or-tools#4985)
        "makespan": solver.objective_value if status in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None,
        "best_bound": solver.best_objective_bound,
        "gap": gap,
        "wall_time_s": solver.wall_time,
        "starts": {k: solver.value(v[0]) for k, v in all_tasks.items()}
                  if status in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None,
    }
    return result


# ft06 (Fisher & Thompson): known optimum = 55
DURATIONS = [
    [1, 3, 6, 7, 3, 6],
    [8, 5, 10, 10, 10, 4],
    [5, 4, 8, 9, 1, 7],
    [5, 5, 5, 3, 8, 9],
    [9, 3, 5, 4, 3, 1],
    [3, 3, 9, 10, 4, 1],
]
MACHINES = [
    [2, 0, 1, 3, 5, 4],
    [1, 2, 4, 5, 0, 3],
    [2, 3, 5, 0, 1, 4],
    [1, 0, 2, 3, 4, 5],
    [2, 1, 4, 5, 0, 3],
    [1, 3, 5, 0, 4, 2],
]

if __name__ == "__main__":
    r = solve_jobshop(MACHINES, DURATIONS)
    print(r["status"], "makespan:", r["makespan"], "bound:", r["best_bound"],
          "gap:", r["gap"], "wall_time:", r["wall_time_s"])
    # Expected: OPTIMAL makespan: 55.0 bound: 55.0 gap: 0.0
```

---

## 7. Sources

- PyPI ortools (versions, Python support): https://pypi.org/project/ortools/
- OR-Tools release notes index: https://developers.google.com/optimization/support/release_notes
- OR-Tools v9.15 GitHub release: https://github.com/google/or-tools/releases/tag/v9.15
- OR-Tools installation: https://developers.google.com/optimization/install
- Job shop docs tutorial (canonical model): https://developers.google.com/optimization/scheduling/job_shop
- CP-SAT solver docs (statuses): https://developers.google.com/optimization/cp/cp_solver
- Repo example: https://github.com/google/or-tools/blob/stable/examples/python/jobshop_ft06_sat.py
- Python cp_model API source: https://github.com/google/or-tools/blob/stable/ortools/sat/python/cp_model.py
- SatParameters proto: https://github.com/google/or-tools/blob/stable/ortools/sat/sat_parameters.proto
- JSPLib benchmark hub (600 s engine benchmark, BKS tables, lower-bound analysis): https://scheduleopt.github.io/benchmarks/jsplib
- Yuraszeck, Werner, Rossit (2026), Mathematics 14(12):2179, MDPI: https://www.mdpi.com/2227-7390/14/12/2179
- Taillard's instance pages: https://mistic.heig-vd.ch/taillard/problemes.dir/ordonnancement.dir/ordonnancement.html
- OptalCP blog on large JSSP benchmarks: https://optalcp.com/blog/large-jobshop-instances
- CP-SAT primer, parameters chapter: https://d-krupke.github.io/cpsat-primer/parameters.html
- Nondeterminism edge-case issue: https://github.com/google/or-tools/issues/3943
- 9.15 known issues: https://github.com/google/or-tools/issues/4985

---

## Actionable summary

- **Pin `ortools==9.15.6755`** (stable, 2026-01-14; Python 3.9–3.14). Our local pin 9.12.4544 (2025-02-17) is 3 releases behind and misses major CP-SAT scheduling-cut improvements; results are not comparable across versions, so record the version in every result file. Avoid 10.0.0rc1 for benchmarks.
- **Model recipe (snake_case API):** `new_interval_var(start, duration, end, name)` per operation (or `new_fixed_size_interval_var(start, duration, name)` to skip end vars), `add_no_overlap(per-machine interval list)`, `add(next.start >= prev.end)` per job step, `add_max_equality(makespan, last-op ends)` + `minimize(makespan)`. CamelCase (`NewIntervalVar`, …) still works but is deprecated.
- **Harness parameters:** `max_time_in_seconds=600`, `num_workers=8` (CP-SAT wants >=8 cores; 0 = all cores), `random_seed` fixed and recorded (default 1), `log_search_progress=True` (+ `log_to_response=True` to capture `solver.solve_log`).
- **Read results via:** `status` (use constants `cp_model.OPTIMAL`/`FEASIBLE`, not `status_name()` — known 9.15 TypeError bug #4985), `solver.objective_value`, `solver.best_objective_bound` (proven lower bound), `solver.wall_time`, `solver.deterministic_time`.
- **Gap:** internal gap = `(objective_value − best_objective_bound) / objective_value` on FEASIBLE, 0 on OPTIMAL; for literature comparisons use BKS-based `(UB − BKS_LB)/UB` against JSPLib's bks.json, since the engine's bound can be weaker than published LBs.
- **Taillard reality check:** Taillard's JSSP sets are 15×15 … 100×20 (not 10×10/20×5/etc. — those sizes come from ft/la/abz/orb/swv/dmu families; don't mix them up with Taillard's flow-shop sizes). Build the instance index from JSPLib (JSON or text format).
- **Expected CP-SAT outcomes (600 s, default params):** all ft/la/orb plus rectangular Taillard sizes (15×15, 20×15, 50×15, 50×20, 100×20) proven optimal in seconds-to-minutes; square 20×20–30×20 are the hard core (CP-SAT closed only 23/80 Taillard in 10 min; ta30, ta32, ta40 and 9 of 10 30×20 remain open); square instances (n/m≈1) are confirmed hardest.
- **CP-SAT vs state of the art:** MDPI 2026 (600 s, 332 instances): OptalCP 191 optima > CP Optimizer 166 > **CP-SAT 144** > Hexaly 116 — expect CP-SAT to trail OptalCP/CPO on proof rate; it remains the strongest fully open-source option.
- **Reproducibility:** parallel CP-SAT is non-deterministic (racing subsolvers, LNS only active with 2+ workers). For replayable runs: `num_workers=1` + fixed `random_seed` + `max_deterministic_time` limit instead of wall time; for the main benchmark, use workers=8, treat results as stochastic, and record seed/workers/CPU.
- **Scale limit:** CP-SAT can spend its whole run in preprocessing on ≥10⁵-operation instances (tai 1000×1000) — keep automated benchmarks ≤ a few thousand operations (all Taillard instances are 2000 ops or fewer).
- **Tighten the model:** domain-restrict the makespan var (LB = max job length / machine load, UB from a greedy schedule) instead of the naive `horizon = sum(durations)`; it speeds up optimality proofs substantially.
- **Use `ortools.sat.python.cp_model` directly** (as decided) — no job_shop_lib wrapper — and guard all `objective_value` reads behind a status check (UNKNOWN means no meaningful objective).
