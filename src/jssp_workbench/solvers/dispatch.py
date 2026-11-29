"""Dispatch-rule policies with explicit schedule generation schemes (SGS).

Implements, with literature-exact definitions (see docs/research/04):

- **SPT** — shortest processing time first; ties broken by earliest start,
  earliest completion, then ``(job_id, position)`` (Panwalker & Iskander 1977).
- **MWKR** — most work remaining first, where remaining work includes the
  candidate operation itself; ties broken by shortest processing time, earliest
  start, earliest completion, then ``(job_id, position)``.

Two schedule generation schemes, always recorded alongside results because
rule quality differs between them:

- ``giffler-thompson`` (default) — active schedule generation; the active
  schedules provably contain an optimum (Giffler & Thompson 1960).
- ``non-delay`` — every scheduled operation must start at the earliest feasible
  time of its iteration.

Every generated schedule is passed through the independent validator before it
leaves this module.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from dataclasses import dataclass

from jssp_workbench.instance_io import InstanceData
from jssp_workbench.perturbations import Unavailability, push_start_past_windows
from jssp_workbench.solvers.base import SolverResult, record_versions
from jssp_workbench.validation import ScheduledOp, assert_valid

RuleName = str  # "spt" | "mwkr" | "random"
SGSName = str  # "giffler-thompson" | "non-delay"


@dataclass(frozen=True)
class _Candidate:
    job_id: int
    position: int
    machine_id: int
    duration: int
    est: int  # earliest feasible start right now
    remaining_work: int  # total duration of this job's unscheduled ops (incl. this one)


def _spt_key(c: _Candidate) -> tuple:
    return (c.duration, c.est, c.est + c.duration, c.job_id, c.position)


def _mwkr_key(c: _Candidate) -> tuple:
    # max remaining work first; ties -> SPT, EST, EC, (job, position)
    return (-c.remaining_work, c.duration, c.est, c.est + c.duration, c.job_id, c.position)


def _make_selector(
    rule: RuleName, rng: random.Random | None
) -> Callable[[list[_Candidate]], _Candidate]:
    if callable(rule):
        # Custom policy hook (RL plugin interface): a callable receives the
        # candidate operation views for the current conflict set and returns
        # its choice. Must be deterministic for a given policy state + seed.
        return rule
    if rule == "spt":
        return lambda candidates: min(candidates, key=_spt_key)
    if rule == "mwkr":
        return lambda candidates: min(candidates, key=_mwkr_key)
    if rule == "random":
        if rng is None:
            raise ValueError("rule 'random' requires a seed")
        return lambda candidates: min(
            candidates, key=lambda c: (rng.random(), c.job_id, c.position)
        )
    raise ValueError(f"unknown rule {rule!r}; expected 'spt', 'mwkr', 'random', or a callable")


def generate_schedule(
    instance: InstanceData,
    rule: RuleName,
    sgs: SGSName = "giffler-thompson",
    seed: int | None = None,
    validate: bool = True,
    unavailability: Unavailability | None = None,
) -> list[ScheduledOp]:
    """Generate a feasible schedule with a priority rule under an explicit SGS.

    With ``unavailability`` windows, an operation's start is pushed past any
    downtime window it would otherwise overlap (deterministic machine-
    availability model); windows are part of the validated feasibility check.
    """
    if sgs not in ("giffler-thompson", "non-delay"):
        raise ValueError(f"unknown SGS {sgs!r}")
    rng = random.Random(seed) if seed is not None else None
    select = _make_selector(rule, rng)

    num_machines = instance.num_machines
    num_jobs = instance.num_jobs
    next_op = [0] * num_jobs
    machine_free = [0] * num_machines
    job_ready = [0] * num_jobs
    scheduled: list[ScheduledOp] = []
    # Generalized instances (machine-split) have fewer ops per job than machines.
    remaining = sum(len(row) for row in instance.machines_matrix)

    while remaining:
        candidates: list[_Candidate] = []
        for j in range(num_jobs):
            k = next_op[j]
            if k >= len(instance.machines_matrix[j]):
                continue
            mid = instance.machines_matrix[j][k]
            dur = instance.duration_matrix[j][k]
            raw_est = max(machine_free[mid], job_ready[j])
            est = raw_est
            if unavailability and unavailability.get(mid):
                est = push_start_past_windows(raw_est, dur, unavailability[mid])
            candidates.append(
                _Candidate(
                    job_id=j,
                    position=k,
                    machine_id=mid,
                    duration=dur,
                    est=est,
                    remaining_work=sum(instance.duration_matrix[j][k:]),
                )
            )

        if sgs == "giffler-thompson":
            ec_min = min(c.est + c.duration for c in candidates)
            best = min(candidates, key=lambda c: (c.est + c.duration, c.job_id, c.position))
            # The argmin-EC operation always belongs to the conflict set: with a
            # zero-duration op (orb07 quirk), EST == EC* and the strict `est <`
            # filter alone would empty the set and crash the selection step.
            conflict = [
                c
                for c in candidates
                if c.machine_id == best.machine_id and (c.est < ec_min or c is best)
            ]
        else:  # non-delay
            est_min = min(c.est for c in candidates)
            conflict = [c for c in candidates if c.est == est_min]

        chosen = select(conflict)
        scheduled.append(
            ScheduledOp(
                job_id=chosen.job_id,
                position=chosen.position,
                machine_id=chosen.machine_id,
                start=chosen.est,
                end=chosen.est + chosen.duration,
            )
        )
        machine_free[chosen.machine_id] = chosen.est + chosen.duration
        job_ready[chosen.job_id] = chosen.est + chosen.duration
        next_op[chosen.job_id] += 1
        remaining -= 1

    if validate:
        assert_valid(instance, scheduled, unavailability=unavailability)
    return scheduled


def solve_with_rule(
    instance: InstanceData,
    rule: RuleName,
    sgs: SGSName = "giffler-thompson",
    seed: int | None = None,
    unavailability: Unavailability | None = None,
) -> SolverResult:
    """Run a dispatch rule and return a fully-provenance-tagged result."""
    t0 = time.perf_counter()
    ops = generate_schedule(
        instance, rule=rule, sgs=sgs, seed=seed, validate=True, unavailability=unavailability
    )
    wall = time.perf_counter() - t0
    return SolverResult(
        solver=f"{rule}@{sgs}",
        instance_name=instance.name,
        matrix_hash=instance.matrix_hash(),
        makespan=max(op.end for op in ops),
        status="VALID",
        wall_time_s=wall,
        best_bound=None,
        params={
            "rule": rule,
            "sgs": sgs,
            "seed": seed,
            "with_unavailability": unavailability is not None,
        },
        versions=record_versions(),
        schedule=ops,
    )
