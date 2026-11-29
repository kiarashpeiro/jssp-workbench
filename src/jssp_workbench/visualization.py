"""Gantt rendering: static PNG and step-by-step animated GIF.

Wraps ``job_shop_lib``'s matplotlib-based Gantt tooling. The workbench converts
its own ``ScheduledOp`` records into ``job_shop_lib`` ``Schedule`` objects so
the rendering never re-derives start times (what you validated is what you see).
"""

from __future__ import annotations

import io
from pathlib import Path

# Must run before anything imports matplotlib.pyplot: the Tk backend spawns
# Tcl handlers that crash when figures are built/destroyed on non-main
# threads (FastAPI workers, pytest). Agg is headless and thread-safe here.
import matplotlib

matplotlib.use("Agg")

from job_shop_lib import JobShopInstance, Schedule, ScheduledOperation  # noqa: E402
from job_shop_lib.visualization.gantt import (  # noqa: E402
    create_gantt_chart_gif,
    plot_gantt_chart,
)

from jssp_workbench.instance_io import InstanceData  # noqa: E402
from jssp_workbench.validation import ScheduledOp  # noqa: E402


def to_job_shop_schedule(
    instance: InstanceData, ops: list[ScheduledOp]
) -> tuple[JobShopInstance, Schedule]:
    """Convert workbench instance+schedule into job_shop_lib objects."""
    jsi = JobShopInstance.from_matrices(
        duration_matrix=instance.duration_matrix,
        machines_matrix=instance.machines_matrix,
        name=instance.name,
    )
    per_machine: dict[int, list[ScheduledOperation]] = {}
    for op in sorted(ops, key=lambda o: (o.start, o.job_id, o.position)):
        operation = jsi.jobs[op.job_id][op.position]
        per_machine.setdefault(op.machine_id, []).append(
            ScheduledOperation(operation=operation, start_time=op.start, machine_id=op.machine_id)
        )
    machine_lists = [per_machine.get(m, []) for m in range(instance.num_machines)]
    return jsi, Schedule(instance=jsi, schedule=machine_lists)


def render_gantt_png(
    instance: InstanceData,
    ops: list[ScheduledOp],
    title: str | None = None,
) -> bytes:
    """Render the complete schedule as a PNG (bytes) via job_shop_lib."""
    import matplotlib.pyplot as plt

    _jsi, schedule = to_job_shop_schedule(instance, ops)
    fig, _ax = plot_gantt_chart(schedule, title=title)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight")
    # Close explicitly: figures created on request threads must not linger in
    # pyplot's global state (Tcl_AsyncDelete crashes on Windows otherwise).
    plt.close(fig)
    return buf.getvalue()


def render_gantt_gif(
    instance: InstanceData,
    ops: list[ScheduledOp],
    gif_path: str | Path,
    fps: int = 2,
) -> Path:
    """Render an animated, step-by-step GIF of the schedule being built.

    Operations are replayed in start-time order (``schedule_history``), which
    reproduces the validated schedule exactly.
    """
    jsi, _schedule = to_job_shop_schedule(instance, ops)
    history = [so for machine_ops in _schedule.schedule for so in machine_ops]
    history.sort(key=lambda so: so.start_time)
    gif_path = Path(gif_path)
    gif_path.parent.mkdir(parents=True, exist_ok=True)
    create_gantt_chart_gif(
        jsi,
        gif_path=str(gif_path),
        schedule_history=history,
        fps=fps,
        remove_frames=True,
    )
    return gif_path
