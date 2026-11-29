"""Run the out-of-distribution evaluation matrix and write reproducible artifacts.

Usage:  python scripts/run_ood_eval.py [--quick]

Default matrix: ft06 + la01-la05, conditions {baseline, utilization (all + subset),
machine split, breakdowns 3/5/7%}, solvers {SPT@G&T, MWKR@G&T, CP-SAT}.
Artifacts: results/ood_eval.json (records) + results/ood_summary.md (tables).
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from jssp_workbench.evaluation import (
    SolverSpecs,
    baseline_condition,
    breakdown_condition,
    condition_comparison_table,
    run_matrix,
    split_condition,
    summarize,
    utilization_condition,
)

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def build_conditions() -> list:
    return [
        baseline_condition(),
        utilization_condition(1.10),  # global utilization shift
        utilization_condition(1.20, machines=[0]),  # load imbalance on machine 0
        split_condition(0.5),
        breakdown_condition(0.03),
        breakdown_condition(0.05),
        breakdown_condition(0.07),
    ]


def markdown_table(df) -> str:
    headers = list(df.columns)
    lines = ["| " + " | ".join(headers) + " |"]
    lines.append("| " + " | ".join("---" for _ in headers) + " |")
    for _, row in df.iterrows():
        cells = []
        for h in headers:
            v = row[h]
            if isinstance(v, float):
                cells.append(f"{v:.4g}")
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="dispatch rules only (no CP-SAT)")
    args = parser.parse_args()

    from jssp_workbench.solvers import CPSATSolver

    specs = SolverSpecs(
        rules=("spt", "mwkr"),
        sgs="giffler-thompson",
        cp_sat=None
        if args.quick
        else CPSATSolver(time_limit_s=10.0, num_workers=1, seed=1),
    )
    conditions = build_conditions()
    instances = ["ft06", "la01", "la02", "la03", "la04", "la05"]

    print(f"running {len(instances)} instances x {len(conditions)} conditions ...", flush=True)
    records = run_matrix(instances, conditions, specs)
    RESULTS_DIR.mkdir(exist_ok=True)

    payload = {
        "description": "JSSP Workbench OOD evaluation — first empirical artifact",
        "instances": instances,
        "conditions": [c.name for c in conditions],
        "n_records": len(records),
        "records": [asdict(r) for r in records],
    }
    (RESULTS_DIR / "ood_eval.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    summary = summarize(records)
    stats = condition_comparison_table(records, [c.name for c in conditions])
    md = [
        "# OOD evaluation — summary",
        "",
        f"Instances: {', '.join(instances)}  ·  Conditions: {len(conditions)}  ·  "
        f"Records: {len(records)}  ·  Solver time limits: CP-SAT 10 s / 1 worker / seed 1",
        "",
        "## Mean makespan and mean paired degradation vs baseline",
        "",
        markdown_table(summary),
        "",
        "## One-sample Wilcoxon signed-rank on paired deltas (H0: median delta = 0)",
        "",
        f"Paired n = {len(instances)} per row; p-values are Holm-Bonferroni corrected across "
        f"the {len(stats) if stats is not None else 0} tests in this family. With n this small, "
        "treat all p-values as exploratory and read effect sizes alongside them.",
        "",
        markdown_table(stats),
        "",
        "Effect size is the matched-pairs rank-biserial correlation (positive = degradation).",
        "",
    ]
    (RESULTS_DIR / "ood_summary.md").write_text("\n".join(md), encoding="utf-8")

    print(f"wrote {RESULTS_DIR / 'ood_eval.json'}")
    print(summary.to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
