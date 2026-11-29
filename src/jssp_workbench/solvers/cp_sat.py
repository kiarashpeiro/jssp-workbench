"""CP-SAT exact solver for the classical JSSP (ortools, snake_case API).

Model: one optional-less interval per operation, ``NoOverlap`` per machine,
precedence along each job, makespan minimization. The makespan variable is
domain-restricted to ``[LB, UB]`` where

- ``LB = max(max job duration sum, max machine load)`` — the two classical
  one-machine / one-job bounds, and
- ``UB`` = makespan of an SPT Giffler–Thompson schedule (computed on the fly),
  which is far tighter than the naive ``sum(all durations)`` horizon and speeds
  up optimality proofs.

Determinism: parallel CP-SAT (``num_workers > 1``) is non-deterministic by
design (racing subsolvers). For replayable runs use ``num_workers=1`` with a
fixed ``random_seed``; benchmark runs with more workers are treated as
stochastic and always record workers + seed + CPU context.
"""

from __future__ import annotations

import time

from ortools.sat.python import cp_model

from jssp_workbench.instance_io import InstanceData
from jssp_workbench.perturbations import Unavailability
from jssp_workbench.solvers.base import SolverResult, record_versions
from jssp_workbench.solvers.dispatch import generate_schedule
from jssp_workbench.validation import ScheduledOp, assert_valid


class CPSATSolver:
    """Exact JSSP solver backed by OR-Tools CP-SAT."""

    def __init__(
        self,
        time_limit_s: float = 10.0,
        num_workers: int = 8,
        seed: int = 1,
        ub_rule: str = "spt",
    ) -> None:
        self.time_limit_s = time_limit_s
        self.num_workers = num_workers
        self.seed = seed
        self.ub_rule = ub_rule

    def solve(
        self, instance: InstanceData, unavailability: Unavailability | None = None
    ) -> SolverResult:
        num_jobs, num_machines = instance.num_jobs, instance.num_machines

        # Tight bounds: LB from job/machine loads, UB from a greedy SPT schedule
        # computed under the same availability windows (downtime only pushes
        # completion later, so the UB remains valid).
        ub_schedule = generate_schedule(
            instance, self.ub_rule, "giffler-thompson", unavailability=unavailability
        )
        ub = max(op.end for op in ub_schedule)
        lb_jobs = max(sum(row) for row in instance.duration_matrix)
        machine_load = [0] * num_machines
        for j in range(num_jobs):
            for k, mid in enumerate(instance.machines_matrix[j]):
                machine_load[mid] += instance.duration_matrix[j][k]
        lb = max(lb_jobs, max(machine_load))
        lb = max(lb, 1)  # guard for degenerate all-zero instances (orb07-like)

        model = cp_model.CpModel()
        starts: dict[tuple[int, int], object] = {}
        ends: dict[tuple[int, int], object] = {}
        machine_intervals: dict[int, list] = {m: [] for m in range(num_machines)}
        job_last_end: list = []

        # Iterate actual operations per job (generalized instances have fewer
        # ops per job than machines after a machine-split).
        for j in range(num_jobs):
            row = instance.machines_matrix[j]
            durs = instance.duration_matrix[j]
            prev_end = None
            for k, mid in enumerate(row):
                dur = durs[k]
                s = model.new_int_var(0, ub, f"s_{j}_{k}")
                e = model.new_int_var(0, ub, f"e_{j}_{k}")
                iv = model.new_interval_var(s, dur, e, f"iv_{j}_{k}")
                starts[(j, k)] = s
                ends[(j, k)] = e
                machine_intervals[mid].append(iv)
                if prev_end is not None:
                    model.add(s >= prev_end)
                prev_end = e
            job_last_end.append(prev_end)

        for mid in range(num_machines):
            if unavailability:
                for i, (s, e) in enumerate(unavailability.get(mid, [])):
                    machine_intervals[mid].append(
                        model.new_fixed_size_interval_var(
                            model.new_constant(s), e - s, f"unav_{mid}_{i}"
                        )
                    )
            model.add_no_overlap(machine_intervals[mid])

        makespan = model.new_int_var(lb, ub, "makespan")
        model.add_max_equality(makespan, [e for e in job_last_end if e is not None])
        model.minimize(makespan)

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = self.time_limit_s
        solver.parameters.num_workers = self.num_workers
        solver.parameters.random_seed = self.seed

        t0 = time.perf_counter()
        status = solver.solve(model)
        wall = time.perf_counter() - t0

        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            raise RuntimeError(
                f"CP-SAT found no feasible schedule for {instance.name!r} "
                f"(status code {status}) after {self.time_limit_s}s"
            )
        status_name = "OPTIMAL" if status == cp_model.OPTIMAL else "FEASIBLE"

        ops: list[ScheduledOp] = []
        for j in range(num_jobs):
            for k, mid in enumerate(instance.machines_matrix[j]):
                start = solver.value(starts[(j, k)])  # type: ignore[arg-type]
                ops.append(
                    ScheduledOp(
                        job_id=j,
                        position=k,
                        machine_id=mid,
                        start=start,
                        end=start + instance.duration_matrix[j][k],
                    )
                )
        # Independent verification before anything downstream trusts this
        # solution — under the same availability windows the model solved with.
        assert_valid(instance, ops, unavailability=unavailability)

        return SolverResult(
            solver=f"cp-sat(w={self.num_workers},seed={self.seed})",
            instance_name=instance.name,
            matrix_hash=instance.matrix_hash(),
            makespan=int(round(solver.objective_value)),
            status=status_name,
            wall_time_s=wall,
            best_bound=int(round(solver.best_objective_bound)),
            params={
                "time_limit_s": self.time_limit_s,
                "num_workers": self.num_workers,
                "seed": self.seed,
                "horizon_ub": ub,
                "model_lb": lb,
                "ub_rule": self.ub_rule,
                "with_unavailability": unavailability is not None,
            },
            versions=record_versions(),
            schedule=ops,
        )
