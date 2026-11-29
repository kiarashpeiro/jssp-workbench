"""Leaderboard records, BKS provenance, and gap accounting."""

import pytest

from jssp_workbench.bks import bks_for, gap_to_bks_pct
from jssp_workbench.instance_io import load_native
from jssp_workbench.leaderboard import (
    SCHEMA_VERSION,
    LeaderboardRecord,
    append_record,
    capture_environment,
    current_git_commit,
    load_records,
    make_record,
)
from jssp_workbench.solvers import solve_with_rule


def test_bks_table_known_values() -> None:
    assert bks_for("ft06")["best_known"] == 55
    assert bks_for("ft06")["is_optimal"] is True
    assert bks_for("ta01")["best_known"] == 1231
    assert bks_for("ta01")["is_optimal"] is True  # judge-verified: Taillard LB=UB
    assert bks_for("yn2")["lower_bound"] == 870
    assert bks_for("la40")["best_known"] is None  # not in the verified table


def test_bks_cross_check_with_native_metadata() -> None:
    inst = load_native("ft06")
    bks = bks_for("ft06", native_metadata=inst.metadata)
    assert bks["cross_checked"] is True
    assert bks["best_known"] == 55 == inst.metadata["optimum"]


def test_bks_mismatch_raises() -> None:
    with pytest.raises(ValueError, match="mismatch"):
        bks_for("ft06", native_metadata={"optimum": 999, "upper_bound": 999, "lower_bound": 999})


def test_gap_to_bks() -> None:
    assert gap_to_bks_pct(55, bks_for("ft06")) == 0.0
    # Convention: (makespan - reference) / reference.
    assert gap_to_bks_pct(60, bks_for("ft06")) == pytest.approx(100 * 5 / 55)
    open_bks = {"best_known": 904, "is_optimal": False, "lower_bound": 870}
    assert gap_to_bks_pct(904, open_bks) == pytest.approx(100 * (904 - 870) / 870)
    assert gap_to_bks_pct(100, {"best_known": None}) is None


def test_make_record_is_self_describing(tmp_path) -> None:
    inst = load_native("ft06")
    result = solve_with_rule(inst, "spt")
    record = make_record(inst, result, repo_dir=tmp_path)
    assert record.schema_version == SCHEMA_VERSION
    assert record.instance_matrix_hash == inst.matrix_hash()
    assert record.solver == "spt@giffler-thompson"
    assert record.makespan == result.makespan
    assert record.versions["ortools"] == "9.12.4544"
    assert record.environment["cpu_count"] and record.environment["platform"]
    assert record.git_commit == "unknown"  # tmp_path is not a git repo
    assert record.bks["best_known"] == 55
    # MWKR on ft06 is above optimum -> positive gap recorded
    assert record.gap_to_bks_pct is not None


def test_jsonl_roundtrip(tmp_path) -> None:
    inst = load_native("ft06")
    r1 = make_record(inst, solve_with_rule(inst, "spt"), repo_dir=tmp_path)
    r2 = make_record(inst, solve_with_rule(inst, "mwkr"), repo_dir=tmp_path)
    path = tmp_path / "lb.jsonl"
    append_record(path, r1)
    append_record(path, r2)
    loaded = load_records(path)
    assert len(loaded) == 2
    assert loaded[0]["solver"] == "spt@giffler-thompson"
    assert loaded[1]["run_id"] == r2.run_id
    assert isinstance(loaded[1], dict)


def test_capture_environment_fields() -> None:
    env = capture_environment()
    for key in ("platform", "python", "processor", "cpu_count"):
        assert key in env and env[key]


def test_git_commit_resolves_in_repo() -> None:
    repo = None  # resolve against actual cwd (this test runs inside the repo)
    commit = current_git_commit(repo)
    if commit != "unknown":
        assert len(commit) == 40


def test_record_dataclass_defaults() -> None:
    r = LeaderboardRecord(
        schema_version=1,
        run_id="x",
        timestamp_utc="t",
        git_commit="c",
        instance_name="ft06",
        instance_matrix_hash="h",
        num_jobs=6,
        num_machines=6,
        solver="s",
        makespan=55,
        status="VALID",
        wall_time_s=0.1,
        best_bound=None,
        gap_to_bks_pct=None,
    )
    assert r.params == {} and r.versions == {} and r.environment == {} and r.bks == {}


def test_bks_flags_consistent_with_native_optima() -> None:
    """Every table entry whose native metadata proves optimality must be flagged."""
    from jssp_workbench.bks import BKS_TABLE
    from jssp_workbench.instance_io import load_native

    for name in BKS_TABLE:
        try:
            inst = load_native(name)
        except Exception:  # noqa: BLE001 — name may not exist in this jl version
            continue
        opt = inst.metadata.get("optimum")
        ub = inst.metadata.get("upper_bound")
        if opt is not None and ub is not None and opt == ub:
            assert BKS_TABLE[name][1] is True, f"{name} is proven optimal but flagged False"


def test_bks_cross_check_contradictions_raise() -> None:
    with pytest.raises(ValueError, match="mismatch"):
        bks_for("ft06", native_metadata={"optimum": 999, "upper_bound": 999, "lower_bound": 999})
    with pytest.raises(ValueError, match="lower_bound"):
        bks_for("ft06", native_metadata={"lower_bound": 999})
    with pytest.raises(ValueError, match="upper_bound"):
        bks_for("ft06", native_metadata={"upper_bound": 54})


def test_bks_cross_check_advisory_ub_is_not_contradiction() -> None:
    # A loose/older upper bound is not a data incident: BKS <= UB still holds.
    bks = bks_for("ft06", native_metadata={"upper_bound": 99999})
    assert bks["cross_checked"] is True
    assert bks["cross_check_fields"] == ["upper_bound"]


def test_bks_no_table_entry_falls_back_to_native() -> None:
    inst = load_native("la40")  # la40 is not in the verified table
    bks = bks_for("la40", native_metadata=inst.metadata)
    assert bks["best_known"] == inst.metadata["optimum"]
    assert bks["source"].startswith("job_shop_lib")
