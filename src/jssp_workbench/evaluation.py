"""Out-of-distribution evaluation harness with paired statistical reporting.

Design (grounded in docs/research/04-dispatch-rules-ood.md):

- Every instance is evaluated under a **baseline** condition and one or more
  shift conditions; because the base instance is held fixed, makespans are
  **paired** across conditions.
- Degradation is measured per instance as the relative makespan change
  ``(condition - baseline) / baseline``; one-sample Wilcoxon signed-rank tests
  the null hypothesis that the median shift is zero, and the matched-pairs
  rank-biserial correlation reports effect size (r in [-1, 1]).
- Every record carries the exact solver parameters and library versions, so a
  leaderboard row is replayable from its metadata alone.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import pandas as pd
from scipy.stats import wilcoxon

from jssp_workbench.instance_io import InstanceData, load_native
from jssp_workbench.perturbations import (
    Unavailability,
    make_unavailability,
    scale_machine_durations,
    split_machines,
)
from jssp_workbench.solvers import CPSATSolver, solve_with_rule

ConditionTransform = Callable[
    [InstanceData], tuple[InstanceData, Unavailability | None, dict]
]


@dataclass(frozen=True)
class Condition:
    """A named shift applied to an instance before evaluation.

    ``transform`` returns ``(perturbed_instance, unavailability, meta)`` where
    ``meta`` records condition context (e.g., achieved downtime fraction and
    window count) that is persisted verbatim into every eval record.
    """

    name: str
    kind: str  # "baseline" | "utilization" | "machine-split" | "breakdown"
    transform: ConditionTransform


@dataclass(frozen=True)
class EvalRecord:
    base_instance: str
    condition: str
    condition_kind: str
    solver: str
    makespan: int
    status: str
    wall_time_s: float
    num_jobs: int
    num_machines: int
    matrix_hash: str
    params: dict = field(default_factory=dict)
    versions: dict = field(default_factory=dict)
    achieved_unavailability: float | None = None
    condition_meta: dict = field(default_factory=dict)


def baseline_condition() -> Condition:
    return Condition("baseline", "baseline", lambda inst: (inst, None, {}))


def utilization_condition(
    scale: float, machines: list[int] | None = None
) -> Condition:
    def transform(inst: InstanceData) -> tuple[InstanceData, Unavailability | None, dict]:
        return scale_machine_durations(inst, scale, machines), None, {}

    label = f"util{'-all' if machines is None else '-m' + ''.join(map(str, machines))}-{scale:g}"
    return Condition(label, "utilization", transform)


def split_condition(fraction: float = 0.5, seed: int = 11) -> Condition:
    def transform(inst: InstanceData) -> tuple[InstanceData, Unavailability | None, dict]:
        count = max(1, int(round(inst.num_machines * fraction)))
        return split_machines(inst, list(range(count)), random.Random(seed)), None, {}

    return Condition(f"split-{fraction:g}", "machine-split", transform)


def breakdown_condition(target: float, seed: int = 7) -> Condition:
    def transform(inst: InstanceData) -> tuple[InstanceData, Unavailability | None, dict]:
        probe = solve_with_rule(inst, "spt")  # horizon hint from a cheap feasible schedule
        horizon = max(op.end for op in probe.schedule)
        windows, achieved = make_unavailability(
            inst.num_machines, target, horizon, random.Random(seed)
        )
        meta = {
            "target_unavailability": target,
            "achieved_unavailability": achieved,
            "num_windows": sum(len(ws) for ws in windows.values()),
            "horizon_hint": horizon,
        }
        return inst, windows, meta

    return Condition(f"breakdown-{target:g}", "breakdown", transform)


@dataclass
class SolverSpecs:
    rules: tuple[str, ...] = ("spt", "mwkr")
    sgs: str = "giffler-thompson"
    cp_sat: CPSATSolver | None = None  # set to enable the exact solver


def run_matrix(
    instance_names: list[str],
    conditions: list[Condition],
    specs: SolverSpecs | None = None,
) -> list[EvalRecord]:
    """Evaluate every (instance, condition, solver) cell and validate each schedule."""
    specs = specs or SolverSpecs()
    records: list[EvalRecord] = []
    for name in instance_names:
        inst = load_native(name)
        for cond in conditions:
            perturbed, windows, cond_meta = cond.transform(inst)
            for rule in specs.rules:
                result = solve_with_rule(
                    perturbed, rule, specs.sgs, seed=0, unavailability=windows
                )
                records.append(
                    EvalRecord(
                        base_instance=name,
                        condition=cond.name,
                        condition_kind=cond.kind,
                        solver=result.solver,
                        makespan=result.makespan,
                        status=result.status,
                        wall_time_s=result.wall_time_s,
                        num_jobs=perturbed.num_jobs,
                        num_machines=perturbed.num_machines,
                        matrix_hash=perturbed.matrix_hash(),
                        params=dict(result.params),
                        versions=dict(result.versions),
                        achieved_unavailability=cond_meta.get("achieved_unavailability"),
                        condition_meta=dict(cond_meta),
                    )
                )
            if specs.cp_sat is not None:
                result = specs.cp_sat.solve(perturbed, unavailability=windows)
                records.append(
                    EvalRecord(
                        base_instance=name,
                        condition=cond.name,
                        condition_kind=cond.kind,
                        solver=result.solver,
                        makespan=result.makespan,
                        status=result.status,
                        wall_time_s=result.wall_time_s,
                        num_jobs=perturbed.num_jobs,
                        num_machines=perturbed.num_machines,
                        matrix_hash=perturbed.matrix_hash(),
                        params=dict(result.params),
                        versions=dict(result.versions),
                        achieved_unavailability=cond_meta.get("achieved_unavailability"),
                        condition_meta=dict(cond_meta),
                    )
                )
    return records


def to_dataframe(records: list[EvalRecord]) -> pd.DataFrame:
    return pd.DataFrame([r.__dict__ for r in records])


def paired_deltas(
    records: list[EvalRecord], condition: str, solver: str, baseline: str = "baseline"
) -> list[float]:
    """Relative makespan change vs baseline, paired per base instance."""
    base = {
        r.base_instance: r.makespan
        for r in records
        if r.condition == baseline and r.solver == solver
    }
    deltas = []
    for r in records:
        if r.condition == condition and r.solver == solver and r.base_instance in base:
            if base[r.base_instance] > 0:
                deltas.append((r.makespan - base[r.base_instance]) / base[r.base_instance])
    return deltas


def rank_biserial(deltas: list[float]) -> float:
    """Matched-pairs rank-biserial correlation for one-sample Wilcoxon (effect size).

    Uses average ranks for ties (matching scipy's Wilcoxon treatment).
    """
    nonzero = [d for d in deltas if d != 0]
    if not nonzero:
        return 0.0
    ordered = sorted(nonzero, key=abs)
    # Average ranks over groups of equal |delta|.
    ranks: list[float] = [0.0] * len(ordered)
    i = 0
    while i < len(ordered):
        j = i
        while j + 1 < len(ordered) and abs(ordered[j + 1]) == abs(ordered[i]):
            j += 1
        avg = (i + j) / 2 + 1  # 1-based average rank of the tie group
        for k in range(i, j + 1):
            ranks[k] = avg
        i = j + 1
    pos = sum(ranks[i] for i, d in enumerate(ordered) if d > 0)
    neg = sum(ranks[i] for i, d in enumerate(ordered) if d < 0)
    total = pos + neg
    return (pos - neg) / total if total else 0.0


def one_sample_wilcoxon(deltas: list[float]) -> dict[str, Any]:
    """Signed-rank test of H0: median paired delta = 0, with rank-biserial effect size.

    ``median_delta`` is the sample median over ALL paired deltas (zero deltas
    are real "no change" observations and stay in the median; they are excluded
    from ``n`` because the Wilcoxon zero_method="wilcox" drops them from the
    test itself).
    """
    import statistics

    n = len([d for d in deltas if d != 0])
    if not deltas:
        return {"n": 0, "statistic": None, "p_value": None, "effect_size": None,
                "median_delta": None}
    stat, p = wilcoxon(deltas, alternative="two-sided", zero_method="wilcox")
    return {
        "n": n,
        "statistic": float(stat),
        "p_value": float(p),
        "effect_size": rank_biserial(deltas),
        "median_delta": float(statistics.median(deltas)),
    }


def holm_adjust(p_values: list[float]) -> list[float]:
    """Holm-Bonferroni step-down adjustment (controls family-wise error rate)."""
    m = len(p_values)
    order = sorted(range(m), key=lambda i: p_values[i])
    adjusted = [0.0] * m
    running_max = 0.0
    for rank, i in enumerate(order):
        running_max = max(running_max, (m - rank) * p_values[i])
        adjusted[i] = min(1.0, running_max)
    return adjusted


def summarize(records: list[EvalRecord]) -> pd.DataFrame:
    """Mean makespan and mean paired delta vs baseline per (solver, condition)."""
    df = to_dataframe(records)
    rows = []
    for (solver, condition), grp in df.groupby(["solver", "condition"]):
        base = df[(df.solver == solver) & (df.condition == "baseline")]
        merged = grp.merge(base[["base_instance", "makespan"]], on="base_instance",
                           suffixes=("", "_baseline"))
        delta = ((merged.makespan - merged.makespan_baseline) / merged.makespan_baseline).mean()
        rows.append(
            {
                "solver": solver,
                "condition": condition,
                "condition_kind": grp.condition_kind.iloc[0],
                "n": len(grp),
                "mean_makespan": grp.makespan.mean(),
                "mean_delta_vs_baseline": delta,
            }
        )
    return pd.DataFrame(rows)


def condition_comparison_table(
    records: list[EvalRecord],
    conditions: list[str],
    baseline: str = "baseline",
) -> pd.DataFrame:
    """Per-solver Wilcoxon table with Holm-Bonferroni correction across all
    (solver, condition) tests in the family.

    Note: paired n is small in typical workbench matrices (one row per base
    instance); treat p-values as exploratory even after correction, and report
    effect sizes alongside.
    """
    rows = []
    solvers = sorted({r.solver for r in records})
    for solver in solvers:
        for condition in conditions:
            if condition == baseline:
                continue
            deltas = paired_deltas(records, condition, solver, baseline)
            test = one_sample_wilcoxon(deltas)
            rows.append({"solver": solver, "condition": condition, **test})
    if rows:
        adjusted = holm_adjust([r["p_value"] for r in rows])
        for r, p_adj in zip(rows, adjusted, strict=True):
            r["p_holm"] = p_adj
    return pd.DataFrame(rows)
