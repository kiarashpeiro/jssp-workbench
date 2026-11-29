"""Out-of-distribution perturbations for JSSP instances.

Three shift families, each documented against the evaluation-gap literature
(docs/research/04-dispatch-rules-ood.md):

1. **Utilization shift** (:func:`scale_machine_durations`) — processing times on
   a chosen machine subset are scaled by α, raising those machines' load.
   Grounded in the processing-time-scaling protocol used in scheduling-RL OOD
   studies; scaling all machines approximates a global utilization shift,
   scaling a subset creates load imbalance.
2. **Machine-count change** (:func:`split_machines`) — a machine is split into
   two alternating machines (durations preserved), increasing machine count
   while keeping total work constant. Valid only when every job has at most one
   operation on the split machine (the classical JSSP constraint "each job
   visits each machine exactly once" must survive). Machine-count *reduction*
   (merging) generally breaks that constraint and is intentionally not
   supported synthetically — use the instance-family protocol instead
   (e.g., la01-05 → la16-20).
3. **Breakdowns** (:func:`make_unavailability`) — per-machine unavailability
   windows calibrated to a target downtime fraction with (MTTR, gap)
   parameters; consumed by the solvers as deterministic machine-availability
   constraints (the standard *scheduling with availability constraints* model).

All perturbations are deterministic under a fixed seed and return instances
that pass :meth:`InstanceData.validate`.
"""

from __future__ import annotations

import math
import random

from jssp_workbench.instance_io import InstanceData

Unavailability = dict[int, list[tuple[int, int]]]


def scale_machine_durations(
    instance: InstanceData,
    scale: float,
    machines: list[int] | None = None,
) -> InstanceData:
    """Scale durations of operations on ``machines`` (default: all) by ``scale``.

    ``scale > 1`` raises load on those machines; ``scale < 1`` lowers it.
    Rounding is deterministic (integers preserve classical JSSP format);
    zero-duration operations stay zero (orb07 quirk).
    """
    machines = machines if machines is not None else list(range(instance.num_machines))
    selected = set(machines)
    new_machines: list[list[int]] = []
    new_durations: list[list[int]] = []
    for j in range(instance.num_jobs):
        machs = instance.machines_matrix[j]
        durs = instance.duration_matrix[j]
        new_durations.append(
            [
                max(0, int(round(d * scale))) if m in selected else d
                for m, d in zip(machs, durs, strict=True)
            ]
        )
        new_machines.append(list(machs))
    out = InstanceData(
        name=f"{instance.name}#scale{scale:g}",
        machines_matrix=new_machines,
        duration_matrix=new_durations,
        metadata={
            **instance.metadata,
            "perturbation": "utilization",
            "scale": scale,
            "machines": sorted(selected),
        },
    )
    out.validate()
    return out


def split_machines(
    instance: InstanceData, machine_ids: list[int], rng: random.Random | None = None
) -> InstanceData:
    """Split each machine in ``machine_ids`` into two machines (count +1 per split).

    Load is redistributed: with ``rng`` (seeded → reproducible), each job's
    operation on a split machine moves to the new machine with probability 0.5;
    without ``rng`` the assignment is deterministic (odd-indexed jobs move).
    Durations are unchanged, so total work is preserved. Jobs holding more than
    one operation on a split machine alternate between the two (and are rejected
    only when that would break the visit-each-machine-once constraint).
    """
    num_machines = instance.num_machines
    new_id_offset = num_machines
    out_machines: list[list[int]] = []
    out_durations: list[list[int]] = []

    # Pre-check: at most one operation per job on each split machine.
    for j in range(instance.num_jobs):
        machs = instance.machines_matrix[j]
        for mid in machine_ids:
            if machs.count(mid) > 1:
                raise ValueError(
                    f"cannot split machine {mid}: job {j} has {machs.count(mid)} "
                    f"operations on it (splitting would break the "
                    f"visit-each-machine-once constraint)"
                )

    for j in range(instance.num_jobs):
        row_m: list[int] = []
        row_d: list[int] = []
        counter: dict[int, int] = {}
        for mid, d in zip(instance.machines_matrix[j], instance.duration_matrix[j], strict=True):
            if mid in set(machine_ids):
                k = counter.get(mid, 0)
                counter[mid] = k + 1
                new_mid = new_id_offset + machine_ids.index(mid)
                if k % 2 == 0:
                    # First (or only) op of this job on this machine: move it to
                    # the new machine half of the time; otherwise keep it here.
                    move = rng.random() < 0.5 if rng is not None else (j % 2 == 1)
                    if not move:
                        new_mid = mid
                else:
                    new_mid = mid  # subsequent ops alternate back
            else:
                new_mid = mid
            row_m.append(new_mid)
            row_d.append(d)
        out_machines.append(row_m)
        out_durations.append(row_d)

    total = num_machines + len(machine_ids)
    out = InstanceData(
        name=f"{instance.name}#split{len(machine_ids)}",
        machines_matrix=out_machines,
        duration_matrix=out_durations,
        metadata={
            **instance.metadata,
            "perturbation": "machine-split",
            "split": machine_ids,
            "num_machines_new": total,
        },
        n_machines=total,
    )
    # Machine ids are valid (all < total); the exactly-once-per-machine check
    # inside validate() now applies to the enlarged machine set.
    out.validate()
    return out


def make_unavailability(
    num_machines: int,
    target_unavailability: float,
    horizon_hint: int,
    rng: random.Random,
    mttr_range: tuple[int, int] = (5, 20),
) -> tuple[Unavailability, float]:
    """Generate per-machine downtime windows hitting ``target_unavailability``.

    Window lengths are drawn uniform from ``mttr_range``; gaps are calibrated
    so the achieved downtime fraction per machine approaches the target over
    ``horizon_hint``. Returns ``(windows, achieved_fraction)`` where windows is
    ``{machine_id: [(start, end), ...]}`` (sorted, disjoint per machine).

    Deterministic for a given ``rng`` state (construct with ``random.Random(seed)``).
    """
    if not 0 < target_unavailability < 1:
        raise ValueError("target_unavailability must be in (0, 1)")
    if horizon_hint <= 0:
        raise ValueError("horizon_hint must be positive")
    windows: Unavailability = {}
    horizon_total = num_machines * horizon_hint
    mean_window = (mttr_range[0] + mttr_range[1]) / 2
    mean_gap = mean_window * (1 - target_unavailability) / target_unavailability
    # Snap the downtime budget up to a whole time unit: fractional budgets would
    # otherwise produce zero-length windows (and a non-terminating loop) once
    # the remaining budget drops below one unit.
    budget = math.ceil(target_unavailability * horizon_hint)
    for mid in range(num_machines):
        machine_windows: list[tuple[int, int]] = []
        placed = 0
        t = int(rng.uniform(0, mean_gap))
        while placed < budget:
            drawn = rng.randint(mttr_range[0], mttr_range[1])
            remaining = budget - placed
            # Clip the final window so the achieved downtime hits the target
            # exactly instead of overshooting by up to one MTTR draw. Windows
            # are always integers (they feed the CP-SAT integer model).
            length = int(min(drawn, remaining))
            machine_windows.append((t, t + length))
            placed += length
            t = t + length + int(rng.uniform(0, 2 * mean_gap))
        windows[mid] = machine_windows
    downtime_total = sum(e - s for ws in windows.values() for s, e in ws)
    achieved = downtime_total / horizon_total if horizon_total else 0.0
    return windows, achieved


def push_start_past_windows(start: int, duration: int, windows: list[tuple[int, int]]) -> int:
    """Earliest feasible start >= ``start`` so [start, start+duration) avoids all windows."""
    t = start
    changed = True
    while changed:
        changed = False
        for s, e in windows:
            if t < e and t + duration > s:
                t = e
                changed = True
    return t
