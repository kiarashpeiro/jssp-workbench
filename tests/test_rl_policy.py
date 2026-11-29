"""RL policy plugin interface: custom policies ride the same validated pipeline."""

import pytest

from jssp_workbench.instance_io import load_native
from jssp_workbench.rl_policy import CandidateView, RandomPolicy, solve_with_policy
from jssp_workbench.solvers import solve_with_rule
from jssp_workbench.validation import validate_schedule


def test_random_policy_is_deterministic_and_valid() -> None:
    inst = load_native("ft06")
    r1 = solve_with_policy(inst, RandomPolicy(seed=42))
    r2 = solve_with_policy(inst, RandomPolicy(seed=42))
    assert r1.makespan == r2.makespan
    assert validate_schedule(inst, r1.schedule) == []
    assert r1.solver.startswith("policy(random(seed=42))")


def test_argmin_duration_policy_reproduces_spt() -> None:
    """A policy that picks the shortest op must match SPT under the same SGS."""

    def shortest_policy(candidates: list[CandidateView]) -> CandidateView:
        return min(
            candidates,
            key=lambda c: (c.duration, c.est, c.est + c.duration, c.job_id, c.position),
        )

    inst = load_native("ft06")
    via_policy = solve_with_policy(inst, shortest_policy)
    via_rule = solve_with_rule(inst, "spt")
    assert via_policy.makespan == via_rule.makespan


def test_policy_receives_feature_views() -> None:
    seen: list[list[CandidateView]] = []

    def recording_policy(candidates: list[CandidateView]) -> CandidateView:
        seen.append(candidates)
        return candidates[0]

    inst = load_native("ft06")
    r = solve_with_policy(inst, recording_policy)
    assert validate_schedule(inst, r.schedule) == []
    assert seen, "policy must be consulted at least once"
    assert all(isinstance(c, CandidateView) for c in seen[0])
    assert all(c.remaining_work >= c.duration for c in seen[0])


def test_misbehaving_policy_raises_clearly() -> None:
    def bad_policy(candidates: list[CandidateView]) -> CandidateView:
        return CandidateView(0, 0, 0, 0, 0, 0, 0)  # not one of the received views

    inst = load_native("ft06")
    with pytest.raises(ValueError, match="not one of the CandidateView"):
        solve_with_policy(inst, bad_policy)
