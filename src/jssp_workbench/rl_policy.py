"""RL policy plugin interface for the workbench.

A trained policy plugs into the same Giffler–Thompson / non-delay machinery as
the dispatch rules: implement a callable that receives the candidate operation
views (see :class:`CandidateView`) for the current conflict set and returns the
chosen one, then call :func:`solve_with_policy`. Every schedule produced this
way passes the same independent validator as every other solver.

The OOD evaluation is the point: a trained policy's degradation under
utilization/machine-count/breakdown shifts is measured with exactly the same
paired statistics as the classical rules — publishing that degradation (even
when negative) is the workbench's scientific purpose.

Example::

    def my_trained_policy(candidates: list[CandidateView]) -> CandidateView:
        features = [(c.duration, c.remaining_work, c.est) for c in candidates]
        idx = my_network.predict(features)   # your trained model
        return candidates[idx]

    result = solve_with_policy(instance, my_trained_policy)
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from jssp_workbench.instance_io import InstanceData
from jssp_workbench.solvers.base import SolverResult, record_versions
from jssp_workbench.solvers.dispatch import generate_schedule


@dataclass(frozen=True)
class CandidateView:
    """Read-only feature view of one candidate operation (RL feature vector)."""

    job_id: int
    position: int
    machine_id: int
    duration: int
    est: int  # earliest feasible start
    remaining_work: int  # job's unscheduled work including this op
    num_remaining_ops: int  # job's unscheduled op count including this op


def _expose(
    candidates: Sequence, instance: InstanceData
) -> list[CandidateView]:
    views = []
    for c in candidates:
        row_len = len(instance.machines_matrix[c.job_id])
        views.append(
            CandidateView(
                job_id=c.job_id,
                position=c.position,
                machine_id=c.machine_id,
                duration=c.duration,
                est=c.est,
                remaining_work=c.remaining_work,
                num_remaining_ops=row_len - c.position,
            )
        )
    return views


def solve_with_policy(
    instance: InstanceData,
    policy: Callable[[list[CandidateView]], object],
    sgs: str = "giffler-thompson",
    seed: int | None = None,
    validate: bool = True,
) -> SolverResult:
    """Solve with an external policy (trained RL or heuristic callable).

    The policy callable receives ``list[CandidateView]`` (the conflict set in
    the chosen SGS) and must return one of the views it received.
    """
    def selector(candidates: list) -> object:
        views = _expose(candidates, instance)
        choice = policy(views)
        for view, candidate in zip(views, candidates, strict=True):
            if view is choice:
                return candidate
        raise ValueError(
            "policy returned an object that is not one of the CandidateView "
            "instances it received"
        )

    t0 = time.perf_counter()
    ops = generate_schedule(instance, selector, sgs=sgs, seed=None, validate=validate)
    wall = time.perf_counter() - t0
    return SolverResult(
        solver=f"policy({getattr(policy, '__name__', 'anonymous')})@{sgs}",
        instance_name=instance.name,
        matrix_hash=instance.matrix_hash(),
        makespan=max(op.end for op in ops),
        status="VALID",
        wall_time_s=wall,
        best_bound=None,
        params={"policy": getattr(policy, "__name__", "anonymous"), "sgs": sgs, "seed": seed},
        versions=record_versions(),
        schedule=ops,
    )


class RandomPolicy:
    """Uniform-at-random policy (seeded) — the sanity baseline for the interface."""

    def __init__(self, seed: int = 0) -> None:
        self.seed = seed
        self._rng = random.Random(seed)

    def __call__(self, candidates: list[CandidateView]) -> CandidateView:
        return self._rng.choice(candidates)

    @property
    def __name__(self) -> str:  # pragma: no cover - cosmetics for record labels
        return f"random(seed={self.seed})"
