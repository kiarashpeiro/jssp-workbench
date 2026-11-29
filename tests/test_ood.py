"""OOD perturbations, breakdown scheduling, and paired statistics."""

import math
import random

import pytest

from jssp_workbench.evaluation import (
    SolverSpecs,
    baseline_condition,
    breakdown_condition,
    holm_adjust,
    one_sample_wilcoxon,
    paired_deltas,
    rank_biserial,
    run_matrix,
    to_dataframe,
    utilization_condition,
)
from jssp_workbench.instance_io import InstanceData, load_native
from jssp_workbench.perturbations import (
    make_unavailability,
    push_start_past_windows,
    scale_machine_durations,
    split_machines,
)
from jssp_workbench.solvers import CPSATSolver, solve_with_rule
from jssp_workbench.validation import validate_schedule


def test_utilization_scale_all_changes_every_duration() -> None:
    inst = load_native("ft06")
    out = scale_machine_durations(inst, 1.25)
    for j in range(inst.num_jobs):
        for k in range(inst.num_machines):
            expected = math.floor(inst.duration_matrix[j][k] * 1.25 + 0.5)
            assert out.duration_matrix[j][k] == expected
    out.validate()


def test_utilization_scale_subset_touches_only_selected_machines() -> None:
    inst = load_native("ft06")
    out = scale_machine_durations(inst, 1.5, machines=[0])
    for j in range(inst.num_jobs):
        for k in range(inst.num_machines):
            mid = inst.machines_matrix[j][k]
            if mid == 0:
                expected = math.floor(inst.duration_matrix[j][k] * 1.5 + 0.5)
                assert out.duration_matrix[j][k] == expected
            else:
                assert out.duration_matrix[j][k] == inst.duration_matrix[j][k]
    out.validate()


def test_machine_split_increases_count_and_preserves_work() -> None:
    inst = load_native("ft06")
    out = split_machines(inst, [0])
    assert out.num_machines == inst.num_machines + 1
    for j in range(inst.num_jobs):
        assert sum(out.duration_matrix[j]) == sum(inst.duration_matrix[j])
    out.validate()  # validates enlarged exactly-once-per-machine structure


def test_machine_split_rejects_multi_visit_jobs() -> None:
    # A job visiting machine 0 twice cannot be split without breaking the
    # classical visit-each-machine-once constraint; the guard must fire.
    bad = InstanceData(
        name="multi",
        machines_matrix=[[0, 0, 1], [0, 1, 2]],
        duration_matrix=[[3, 4, 5], [1, 1, 1]],
    )
    with pytest.raises(ValueError, match="cannot split machine 0"):
        split_machines(bad, [0])


def test_unavailability_windows_are_disjoint_and_calibrated() -> None:
    windows, achieved = make_unavailability(4, 0.05, 500, random.Random(7))
    for mid, ws in windows.items():
        ws_sorted = sorted(ws)
        for (_s1, e1), (s2, _e2) in zip(ws_sorted, ws_sorted[1:], strict=False):
            assert e1 <= s2, f"machine {mid} has overlapping downtime windows"
        for s, e in ws_sorted:
            assert 0 <= s < e
    assert abs(achieved - 0.05) < 0.01, achieved
    windows2, achieved2 = make_unavailability(4, 0.05, 500, random.Random(7))
    assert windows == windows2 and achieved == achieved2


def test_push_start_past_windows_cases() -> None:
    windows = [(10, 20), (30, 40)]
    assert push_start_past_windows(0, 5, windows) == 0  # fits before first
    assert push_start_past_windows(8, 5, windows) == 20  # spans first window
    assert push_start_past_windows(15, 3, windows) == 20  # inside first window
    assert push_start_past_windows(18, 14, windows) == 40  # spans both windows
    assert push_start_past_windows(22, 5, windows) == 22  # fits between
    assert push_start_past_windows(35, 10, windows) == 40  # spans second window


def test_dispatch_respects_unavailability() -> None:
    inst = load_native("ft06")
    windows, achieved = make_unavailability(inst.num_machines, 0.05, 200, random.Random(3))
    ops = solve_with_rule(inst, "spt", unavailability=windows).schedule
    assert validate_schedule(inst, ops, unavailability=windows) == []
    # Downtime must show up in the record's provenance.
    r = solve_with_rule(inst, "spt", unavailability=windows)
    assert r.params["with_unavailability"] is True


def test_cp_sat_respects_unavailability_and_only_gets_worse() -> None:
    inst = load_native("ft06")
    solver = CPSATSolver(time_limit_s=30, num_workers=1, seed=1)
    base = solver.solve(inst)
    windows, _ = make_unavailability(inst.num_machines, 0.05, 200, random.Random(3))
    constrained = solver.solve(inst, unavailability=windows)
    assert validate_schedule(inst, constrained.schedule, unavailability=windows) == []
    assert constrained.makespan >= base.makespan, (
        "adding downtime constraints cannot reduce the optimum"
    )


def test_paired_statistics_detect_systematic_shift() -> None:
    deltas = [0.05 + 0.01 * i for i in range(12)]  # all positive -> degradation
    test = one_sample_wilcoxon(deltas)
    assert test["p_value"] < 0.001
    assert test["effect_size"] == pytest.approx(1.0)
    assert rank_biserial([0.1, -0.1]) == 0.0
    null_case = one_sample_wilcoxon([0.1, -0.1, 0.05, -0.05, 0.02, -0.02])
    assert null_case["p_value"] > 0.05


def test_paired_deltas_pair_by_instance() -> None:
    inst_names = ["ft06", "la01"]
    conditions = [baseline_condition(), utilization_condition(1.1)]
    records = run_matrix(inst_names, conditions, SolverSpecs(rules=("spt",), cp_sat=None))
    deltas = paired_deltas(records, conditions[1].name, "spt@giffler-thompson")
    assert len(deltas) == 2
    assert all(d > 0 for d in deltas), "scaling all durations up must not help"


def test_run_matrix_end_to_end_dispatch_only() -> None:
    conditions = [
        baseline_condition(),
        utilization_condition(1.1),
        breakdown_condition(0.05),
    ]
    records = run_matrix(
        ["ft06", "la01"], conditions, SolverSpecs(rules=("spt", "mwkr"), cp_sat=None)
    )
    df = to_dataframe(records)
    assert len(records) == 2 * 3 * 2
    assert set(df.solver) == {"spt@giffler-thompson", "mwkr@giffler-thompson"}
    assert (df.status == "VALID").all()
    assert (df.wall_time_s >= 0).all()


def test_breakdown_condition_carries_windows() -> None:
    inst = load_native("ft06")
    cond = breakdown_condition(0.05, seed=7)
    _, windows, meta = cond.transform(inst)
    assert windows is not None
    assert any(ws for ws in windows.values())
    assert meta["achieved_unavailability"] == pytest.approx(0.05, abs=0.01)
    assert meta["num_windows"] > 0


def test_split_instance_solves_end_to_end() -> None:
    """Regression: split instances are generalized JSSP (fewer ops than machines)."""
    from jssp_workbench.perturbations import split_machines

    split = split_machines(load_native("ft06"), [0, 1])
    assert split.num_machines == 8
    assert sum(len(row) for row in split.machines_matrix) == 36  # ops unchanged

    for rule in ("spt", "mwkr"):
        r = solve_with_rule(split, rule)
        assert validate_schedule(split, r.schedule) == []

    r = CPSATSolver(time_limit_s=30, num_workers=1, seed=1).solve(split)
    assert validate_schedule(split, r.schedule) == []
    assert r.makespan >= sum(max(row) for row in split.duration_matrix) // 4  # sanity floor


def test_run_matrix_includes_split_condition() -> None:
    from jssp_workbench.evaluation import split_condition

    records = run_matrix(
        ["ft06"],
        [baseline_condition(), split_condition(0.5)],
        SolverSpecs(rules=("spt",), cp_sat=None),
    )
    assert len(records) == 2
    split_rows = [r for r in records if "split" in r.condition]
    # round(6 * 0.5) = 3 machines split -> 6 + 3 = 9 machines
    assert split_rows and split_rows[0].num_machines == 9


def test_orb07_zero_duration_all_sgs_configs() -> None:
    """P0 regression: G&T must not crash on zero-duration ops (orb07 quirk)."""
    from jssp_workbench.instance_io import load_native

    inst = load_native("orb07")
    optimum = inst.metadata["optimum"]
    for rule in ("spt", "mwkr"):
        for sgs in ("giffler-thompson", "non-delay"):
            r = solve_with_rule(inst, rule, sgs)
            assert validate_schedule(inst, r.schedule) == []
            assert r.makespan >= optimum


def test_median_delta_is_true_median() -> None:
    test = one_sample_wilcoxon([0.1, 0.2, 0.3, 0.4])
    assert test["median_delta"] == 0.25  # average of middle pair, not upper element
    test2 = one_sample_wilcoxon([0.0, 0.0, 0.1, 0.3])
    assert test2["median_delta"] == 0.05  # zeros stay in the median
    assert test2["n"] == 2  # ...but are excluded from the Wilcoxon sample size


def test_holm_adjust_monotone_and_bounded() -> None:
    adjusted = holm_adjust([0.01, 0.04, 0.03])
    assert all(a >= p for a, p in zip(adjusted, [0.01, 0.04, 0.03], strict=True))
    assert all(0 <= a <= 1 for a in adjusted)
    assert adjusted[0] == pytest.approx(0.03)
    assert adjusted[1] == pytest.approx(0.06)
    assert adjusted[2] == pytest.approx(0.06)
