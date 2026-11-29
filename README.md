# JSSP Workbench

**The reproducible benchmark hub for Job Shop Scheduling (JSSP).**

Race a CP-SAT exact solver against dispatch rules (SPT, MWKR) and — optionally — a trained
RL policy on the classical benchmark suites (Taillard, Lawrence, Fisher-Thompson, …), then
stress the winners with **out-of-distribution tests**: utilization shifts, machine-count
changes, and machine breakdowns. Animated Gantt charts ship built-in; every leaderboard row
is pinned and Docker-reproducible.

## Why this exists

The scheduling-RL literature routinely evaluates learned policies **only in-distribution** —
the same sizes, durations, and noise-free machines they were trained on. This workbench makes
the failure mode measurable: every policy faces the same perturbed instances, and even a
negative result ("the RL policy degrades under breakdown shift") is a publishable finding.

## Features

| Feature | Status |
| --- | --- |
| Taillard-format upload + parser (native 6-int **and** pairs 5-int variants, auto-detected) | ✅ |
| Data verification: sha-pinned OR-Library fetch, BKS cross-check vs `job_shop_lib` metadata, committed verification registry (`scripts/verify_data.py` → `data/verification/`) | ✅ |
| CP-SAT exact solver (ortools pinned; LB/UB-tightened makespan domain; deterministic mode) | ✅ |
| Dispatch rules: SPT, MWKR — **first-party** Giffler–Thompson + non-delay SGS with literature-exact tie-breaking | ✅ |
| Independent schedule validator (hard gate on every solver output) | ✅ |
| OOD perturbations: utilization shift, machine-count change, breakdowns + paired Wilcoxon with Holm correction | ✅ |
| Animated Gantt (matplotlib frames → GIF via `job_shop_lib`) + static PNG | ✅ |
| FastAPI web app: upload → race → Gantt | ✅ |
| Pinned, Docker-reproducible leaderboard (digest-pinned image, lock-installed deps) | ✅ |
| RL policy plugin interface (`solve_with_policy`, seeded `RandomPolicy` baseline; trained policies plug in) | ✅ |

`job_shop_lib` is used for instance loading, bundled benchmark metadata, and Gantt
rendering/animation — the scheduling solvers and the validator are first-party code, so
every number in the leaderboard is reproducible from this repo's own implementations.

## Quickstart

```bash
python -m venv .venv
.venv/Scripts/pip install -e ".[dev]"      # Windows; use .venv/bin/pip on POSIX
.venv/Scripts/pytest
```

All dependency versions are pinned exactly (see `pyproject.toml`), and
`requirements.lock` freezes the full environment including transitives. The
Docker image installs from that lock on a digest-pinned base; leaderboard rows
record the lock's sha256 (and the image digest when the run happened inside the
image), and CI exports the built image id on every push.

## Data provenance

Benchmark instances are verified three ways before use:

1. **OR-Library** (J.E. Beasley, Brunel University) — `jobshop1.txt` / `jobshop2.txt`, HTTP-checked.
2. **[jobshop.jjvh.nl](http://jobshop.jjvh.nl/index.php)** — independent mirror with best-known makespans.
3. **Native load via [`job_shop_lib` 1.7.2](https://pypi.org/project/job-shop-lib/)** (MIT) — 162 bundled
   instances carrying `optimum` / `lower_bound` / `upper_bound` metadata from the literature.

Benchmarks and best-known values are attributed to their original authors; the full bibliography
lives in `docs/research/`. No instance data is redistributed from paywalled or license-restricted
sources.

## Roadmap

- **Jan–Mar 2027** — IISE regional conference paper (benchmark + OOD methodology).
- **~July 2027** — WSC 2027 extended abstract (MASM track).
- **Ongoing** — JOSS submission once the public-history clock starts on first public release.

## License

MIT — see [LICENSE](LICENSE).
