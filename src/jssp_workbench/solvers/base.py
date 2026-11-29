"""Solver result record with full provenance."""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from importlib.metadata import version
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from jssp_workbench.validation import ScheduledOp


@dataclass(frozen=True)
class SolverResult:
    """One solver run on one instance, self-describing for the leaderboard."""

    solver: str
    instance_name: str
    matrix_hash: str
    makespan: int
    status: str  # "OPTIMAL" | "FEASIBLE" | "VALID"
    wall_time_s: float
    best_bound: int | None  # CP-SAT proven lower bound; None for dispatch rules
    params: dict = field(default_factory=dict)
    versions: dict = field(default_factory=dict)
    schedule: list[ScheduledOp] = field(default_factory=list)

    @property
    def gap_to_bound_pct(self) -> float | None:
        """Gap between achieved makespan and the solver's proven bound (CP-SAT only)."""
        if self.best_bound is None or self.makespan <= 0:
            return None
        return 100.0 * (self.makespan - self.best_bound) / self.makespan


def record_versions() -> dict[str, str]:
    """Capture the exact software versions this run used (reproducibility contract)."""
    import jssp_workbench

    return {
        "python": sys.version.split()[0],
        "jssp_workbench": jssp_workbench.__version__,
        "job_shop_lib": version("job-shop-lib"),
        "ortools": version("ortools"),
    }
