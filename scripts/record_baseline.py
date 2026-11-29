"""Record a leaderboard baseline: solvers x instances -> results/leaderboard.jsonl.

Every row is self-describing (versions, params, environment, git commit, BKS
provenance) so the run can be replayed inside the pinned Docker image.

Usage: python scripts/record_baseline.py [--instances ft06,la01,...] [--cp-limit 10]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from jssp_workbench.instance_io import load_native
from jssp_workbench.leaderboard import append_record, make_record
from jssp_workbench.solvers import CPSATSolver, solve_with_rule

REPO = Path(__file__).resolve().parent.parent
LEADERBOARD = REPO / "results" / "leaderboard.jsonl"

DEFAULT_INSTANCES = ["ft06", "la01", "la02", "la03", "la04", "la05", "abz5", "abz6"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instances", default=",".join(DEFAULT_INSTANCES))
    parser.add_argument("--cp-limit", type=float, default=10.0)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()

    names = [n.strip() for n in args.instances.split(",") if n.strip()]
    cp = CPSATSolver(time_limit_s=args.cp_limit, num_workers=args.workers, seed=1)

    n_rows = 0
    for name in names:
        inst = load_native(name)
        for rule in ("spt", "mwkr"):
            result = solve_with_rule(inst, rule)
            append_record(LEADERBOARD, make_record(inst, result, repo_dir=REPO))
            n_rows += 1
        result = cp.solve(inst)
        append_record(LEADERBOARD, make_record(inst, result, repo_dir=REPO))
        n_rows += 1
        print(
            f"{name}: spt={solve_with_rule(inst, 'spt').makespan} "
            f"mwkr={solve_with_rule(inst, 'mwkr').makespan} cp-sat={result.makespan} "
            f"({result.status})",
            flush=True,
        )
    print(f"appended {n_rows} records to {LEADERBOARD}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
