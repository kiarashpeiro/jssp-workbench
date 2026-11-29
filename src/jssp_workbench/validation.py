"""Independent schedule feasibility validation.

This module deliberately does NOT reuse ``job_shop_lib``'s built-in checks: the
workbench's scientific claims rest on a validator that is independent of both
the solvers and the library that renders their schedules. Every solver in this
repo must pass :func:`assert_valid` before its result is reported.
"""

from __future__ import annotations

from dataclasses import dataclass

from jssp_workbench.instance_io import InstanceData
from jssp_workbench.perturbations import Unavailability


@dataclass(frozen=True)
class ScheduledOp:
    """One scheduled operation in a format both solvers and the web app share."""

    job_id: int
    position: int
    machine_id: int
    start: int
    end: int


def validate_schedule(
    instance: InstanceData,
    ops: list[ScheduledOp],
    unavailability: Unavailability | None = None,
) -> list[str]:
    """Return a list of feasibility violations (empty list = feasible).

    When ``unavailability`` windows are given, operations must additionally fit
    entirely inside the available time of their machine.
    """
    errors: list[str] = []
    # Generalized instances (machine-split) have fewer ops per job than machines.
    n_ops = sum(len(row) for row in instance.machines_matrix)
    if len(ops) != n_ops:
        errors.append(f"expected {n_ops} scheduled operations, got {len(ops)}")

    seen: dict[tuple[int, int], ScheduledOp] = {}
    for op in ops:
        key = (op.job_id, op.position)
        if key in seen:
            errors.append(f"operation {key} scheduled more than once")
        seen[key] = op

    # Every operation accounted for, with correct machine and duration.
    for j in range(instance.num_jobs):
        for k in range(len(instance.machines_matrix[j])):
            op = seen.get((j, k))
            if op is None:
                errors.append(f"operation ({j},{k}) not scheduled")
                continue
            if op.machine_id != instance.machines_matrix[j][k]:
                errors.append(
                    f"operation ({j},{k}) on machine {op.machine_id}, "
                    f"should be {instance.machines_matrix[j][k]}"
                )
            dur = instance.duration_matrix[j][k]
            if op.end - op.start != dur:
                errors.append(
                    f"operation ({j},{k}) spans {op.end - op.start}, duration is {dur}"
                )
            if op.start < 0:
                errors.append(f"operation ({j},{k}) starts before t=0")

    # Intra-job precedence.
    for j in range(instance.num_jobs):
        for k in range(len(instance.machines_matrix[j]) - 1):
            a, b = seen.get((j, k)), seen.get((j, k + 1))
            if a is None or b is None:
                continue
            if b.start < a.end:
                errors.append(
                    f"job {j}: precedence violated — op ({j},{k + 1}) starts at "
                    f"{b.start} before op ({j},{k}) ends at {a.end}"
                )

    # Machine no-overlap.
    by_machine: dict[int, list[ScheduledOp]] = {}
    for op in ops:
        by_machine.setdefault(op.machine_id, []).append(op)
    for mid, machine_ops in by_machine.items():
        machine_ops.sort(key=lambda o: o.start)
        for a, b in zip(machine_ops, machine_ops[1:], strict=False):
            if b.start < a.end:
                errors.append(
                    f"machine {mid}: overlap — op ({a.job_id},{a.position}) "
                    f"[{a.start},{a.end}) and op ({b.job_id},{b.position}) "
                    f"[{b.start},{b.end})"
                )

    # Unavailability windows: operations must fit between downtimes.
    if unavailability:
        for op in ops:
            for s, e in unavailability.get(op.machine_id, []):
                if op.end > s and op.start < e:
                    errors.append(
                        f"machine {op.machine_id}: op ({op.job_id},{op.position}) "
                        f"[{op.start},{op.end}) overlaps downtime [{s},{e})"
                    )

    return errors


def assert_valid(
    instance: InstanceData,
    ops: list[ScheduledOp],
    unavailability: Unavailability | None = None,
) -> None:
    """Raise ``ValueError`` listing every violation if the schedule is infeasible."""
    errors = validate_schedule(instance, ops, unavailability=unavailability)
    if errors:
        detail = "\n".join(f"  - {e}" for e in errors[:20])
        more = "" if len(errors) <= 20 else f"\n  ... and {len(errors) - 20} more"
        raise ValueError(f"infeasible schedule ({len(errors)} violations):\n{detail}{more}")
