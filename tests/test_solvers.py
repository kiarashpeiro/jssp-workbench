"""Solver tests: dispatch rules, CP-SAT optimality, independent validation."""

import pytest

from jssp_workbench.instance_io import InstanceData, load_native
from jssp_workbench.solvers import CPSATSolver, generate_schedule, solve_with_rule
from jssp_workbench.validation import ScheduledOp, validate_schedule


def test_spt_giffler_thompson_ft06_is_feasible_and_deterministic() -> None:
    inst = load_native("ft06")
    r1 = solve_with_rule(inst, "spt", "giffler-thompson")
    r2 = solve_with_rule(inst, "spt", "giffler-thompson")
    assert r1.makespan == r2.makespan, "SPT must be deterministic without a seed"
    assert r1.makespan >= 55, "SPT cannot beat the known optimum on ft06"
    assert validate_schedule(inst, r1.schedule) == []


def test_mwkr_ft06_is_feasible() -> None:
    inst = load_native("ft06")
    r = solve_with_rule(inst, "mwkr", "giffler-thompson")
    assert r.makespan >= 55
    assert validate_schedule(inst, r.schedule) == []


def test_non_delay_and_giffler_thompson_both_feasible() -> None:
    inst = load_native("la01")
    for sgs in ("giffler-thompson", "non-delay"):
        r = solve_with_rule(inst, "spt", sgs)
        assert validate_schedule(inst, r.schedule) == []
        assert r.params["sgs"] == sgs


def test_random_rule_requires_seed() -> None:
    inst = load_native("ft06")
    with pytest.raises(ValueError, match="seed"):
        generate_schedule(inst, "random")
    r = solve_with_rule(inst, "random", "giffler-thompson", seed=42)
    r2 = solve_with_rule(inst, "random", "giffler-thompson", seed=42)
    assert r.makespan == r2.makespan, "same seed must reproduce same schedule"


def test_dispatch_result_records_provenance() -> None:
    inst = load_native("ft06")
    r = solve_with_rule(inst, "mwkr")
    assert r.matrix_hash == inst.matrix_hash()
    assert r.status == "VALID"
    assert r.best_bound is None
    assert r.versions["job_shop_lib"] == "1.7.2"
    assert "ortools" in r.versions


TINY = InstanceData(
    name="tiny",
    machines_matrix=[[0, 1], [0, 1]],
    duration_matrix=[[5, 5], [5, 5]],
)


def _handmade() -> list[ScheduledOp]:
    """Feasible schedule for TINY: job0 then job1 on each machine, no overlap."""
    return [
        ScheduledOp(0, 0, 0, 0, 5),
        ScheduledOp(0, 1, 1, 5, 10),
        ScheduledOp(1, 0, 0, 5, 10),
        ScheduledOp(1, 1, 1, 10, 15),
    ]


def test_validator_accepts_valid_handmade_schedule() -> None:
    assert validate_schedule(TINY, _handmade()) == []


def test_validator_catches_machine_overlap() -> None:
    ops = [
        ScheduledOp(0, 0, 0, 0, 5),
        ScheduledOp(0, 1, 1, 5, 10),
        ScheduledOp(1, 0, 0, 3, 8),  # overlaps (0,0) on machine 0
        ScheduledOp(1, 1, 1, 10, 15),
    ]
    errors = validate_schedule(TINY, ops)
    assert any("overlap" in e for e in errors)


def test_validator_catches_precedence_and_duration_and_missing() -> None:
    bad_precedence = [
        ScheduledOp(0, 0, 0, 5, 10),
        ScheduledOp(0, 1, 1, 0, 5),  # starts before predecessor ends
        ScheduledOp(1, 0, 0, 0, 5),
        ScheduledOp(1, 1, 1, 10, 15),
    ]
    assert any("precedence" in e for e in validate_schedule(TINY, bad_precedence))

    bad_duration = [
        ScheduledOp(0, 0, 0, 0, 4),  # duration is 5
        ScheduledOp(0, 1, 1, 5, 10),
        ScheduledOp(1, 0, 0, 5, 10),
        ScheduledOp(1, 1, 1, 10, 15),
    ]
    assert any("duration" in e for e in validate_schedule(TINY, bad_duration))

    missing = _handmade()[:-1]
    assert any("not scheduled" in e for e in validate_schedule(TINY, missing))


def test_validator_catches_wrong_duration() -> None:
    inst = load_native("ft06")
    good = generate_schedule(inst, "spt")
    warped = [
        ScheduledOp(o.job_id, o.position, o.machine_id, o.start, o.end + 1)
        if (o.job_id, o.position) == (0, 0)
        else o
        for o in good
    ]
    assert validate_schedule(inst, warped), "duration mismatch must be flagged"


@pytest.mark.slow
def test_cp_sat_ft06_proves_optimum() -> None:
    inst = load_native("ft06")
    r = CPSATSolver(time_limit_s=30, num_workers=1, seed=1).solve(inst)
    assert r.status == "OPTIMAL"
    assert r.makespan == 55
    assert r.best_bound == 55
    assert r.gap_to_bound_pct == 0.0
    assert validate_schedule(inst, r.schedule) == []


@pytest.mark.slow
def test_cp_sat_la01_reaches_known_optimum() -> None:
    inst = load_native("la01")
    expected = inst.metadata["optimum"]
    r = CPSATSolver(time_limit_s=60, num_workers=1, seed=1).solve(inst)
    assert r.status == "OPTIMAL"
    assert r.makespan == expected
    assert validate_schedule(inst, r.schedule) == []


def test_cp_sat_feasible_schedule_passes_independent_validator() -> None:
    inst = load_native("ft06")
    r = CPSATSolver(time_limit_s=2, num_workers=1, seed=1).solve(inst)
    # Even when it cannot finish the proof, the returned schedule must be valid.
    assert validate_schedule(inst, r.schedule) == []
    assert r.status in ("OPTIMAL", "FEASIBLE")
    assert r.versions["ortools"]
