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

## Features (planned / status)

| Feature | Status |
| --- | --- |
| Taillard-format instance upload + parser | 🚧 in progress |
| 3-way data verification (OR-Library, jobshop.jjvh.nl, job_shop_lib native) | 🚧 in progress |
| CP-SAT exact solver (ortools, pinned) | 🚧 in progress |
| Dispatch rules: SPT, MWKR (via `job_shop_lib`) | 🚧 in progress |
| Independent schedule validator (completeness, precedence, no-overlap) | 🚧 in progress |
| OOD perturbations: utilization shift, machine-count change, breakdowns | ⏳ planned |
| Animated Gantt (matplotlib frames → GIF, via `job_shop_lib`) | ⏳ planned |
| FastAPI web app: upload → race → Gantt → leaderboard | ⏳ planned |
| Pinned, Docker-reproducible leaderboard (CI-built image) | ⏳ planned |
| RL policy plugin interface (optional) | ⏳ planned |

## Quickstart

```bash
python -m venv .venv
.venv/Scripts/pip install -e ".[dev]"      # Windows; use .venv/bin/pip on POSIX
.venv/Scripts/pytest
```

All dependency versions are pinned exactly (see `pyproject.toml`); a lock snapshot of the
full environment ships with every leaderboard row, and a Docker image (built in CI) is the
reproducibility anchor.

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
