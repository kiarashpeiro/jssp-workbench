"""JSSP Workbench web app: upload -> race -> Gantt -> leaderboard row.

Run with ``jssp-serve`` (installed console script) or
``uvicorn jssp_workbench.webapp.main:app``.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from jssp_workbench.instance_io import InstanceData, load_native, parse_jobshop1, parse_taillard
from jssp_workbench.solvers import CPSATSolver, solve_with_rule
from jssp_workbench.visualization import render_gantt_gif, render_gantt_png

STATIC_DIR = Path(__file__).resolve().parent / "static"

BUNDLED_INSTANCE_NAMES: list[str] = (
    ["ft06", "ft10", "ft20", "abz5", "abz6"]
    + [f"la{i:02d}" for i in list(range(1, 11)) + list(range(16, 21))]
    + [f"orb{i:02d}" for i in range(1, 6)]
    + [f"swv{i:02d}" for i in range(1, 6)]
    + [f"ta{i:02d}" for i in range(1, 11)]
)

app = FastAPI(
    title="JSSP Workbench",
    description="Reproducible benchmark hub for job shop scheduling.",
    version="0.1.0",
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


MAX_UPLOAD_CHARS = 200_000  # ~ protects the API from pathological payloads
MAX_OPS_FOR_RACE = 10_000  # keeps interactive CP-SAT runs bounded


class RaceRequest(BaseModel):
    instance_name: str | None = None
    upload_text: str | None = Field(default=None, description="Taillard-format instance text")
    time_limit_s: float = Field(default=5.0, gt=0, le=600)
    rules: list[str] = Field(default=["spt", "mwkr"])
    with_cp_sat: bool = True


class GanttRequest(BaseModel):
    instance_name: str | None = None
    upload_text: str | None = None
    schedule: list[list[int]]  # rows: [job_id, position, machine_id, start, end]
    format: str = Field(default="png", pattern="^(png|gif)$")
    fps: int = Field(default=2, ge=1, le=10)


def resolve_instance(req: RaceRequest | GanttRequest) -> InstanceData:
    if req.upload_text:
        try:
            return parse_taillard(req.upload_text, name="uploaded")
        except ValueError:
            pass
        try:
            parsed = parse_jobshop1(req.upload_text)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=f"unparseable instance: {exc}") from exc
        if len(parsed) != 1:
            raise HTTPException(
                status_code=400,
                detail=f"upload must contain exactly one instance, found {len(parsed)}",
            )
        return next(iter(parsed.values()))
    if req.instance_name:
        try:
            return load_native(req.instance_name)
        except KeyError as exc:
            raise HTTPException(
                status_code=404, detail=f"unknown instance {req.instance_name!r}"
            ) from exc
    raise HTTPException(status_code=400, detail="provide instance_name or upload_text")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/healthz")
def healthz() -> dict[str, str]:
    """Smoke-test endpoint (used by the CI Docker job)."""
    return {"status": "ok", "app": "jssp-workbench"}


@app.get("/api/instances")
def instances() -> dict[str, Any]:
    return {"instances": BUNDLED_INSTANCE_NAMES}


@app.post("/api/race")
def race(req: RaceRequest) -> dict[str, Any]:
    """Race dispatch rules and CP-SAT on one instance; every schedule validated."""
    if req.upload_text and len(req.upload_text) > MAX_UPLOAD_CHARS:
        raise HTTPException(status_code=413, detail="upload too large")
    unknown = [r for r in req.rules if r not in ("spt", "mwkr", "random")]
    if unknown:
        raise HTTPException(status_code=400, detail=f"unknown rules {unknown!r}")
    if not req.rules and not req.with_cp_sat:
        raise HTTPException(status_code=400, detail="select at least one solver to race")
    rules = req.rules
    inst = resolve_instance(req)
    if inst.num_jobs * sum(len(row) for row in inst.machines_matrix) > MAX_OPS_FOR_RACE:
        raise HTTPException(
            status_code=400,
            detail="instance too large for an interactive race; use the CLI harness",
        )
    results: list[dict[str, Any]] = []

    for rule in rules:
        result = solve_with_rule(inst, rule, "giffler-thompson", seed=0)
        results.append(_result_payload(result.solver, result, inst))

    if req.with_cp_sat:
        solver = CPSATSolver(time_limit_s=req.time_limit_s, num_workers=1, seed=1)
        result = solver.solve(inst)
        results.append(_result_payload(result.solver, result, inst))

    best = min(results, key=lambda r: r["makespan"])
    return {
        "instance": {
            "name": inst.name,
            "num_jobs": inst.num_jobs,
            "num_machines": inst.num_machines,
            "matrix_hash": inst.matrix_hash(),
            "metadata": inst.metadata,
        },
        "results": results,
        "best_solver": best["solver"],
        "versions_ok": all(len(r["versions"]) >= 3 for r in results),
    }


def _result_payload(solver_name: str, result, inst: InstanceData) -> dict[str, Any]:
    return {
        "solver": solver_name,
        "makespan": result.makespan,
        "status": result.status,
        "wall_time_s": round(result.wall_time_s, 4),
        "best_bound": result.best_bound,
        "gap_to_bound_pct": result.gap_to_bound_pct,
        "versions": result.versions,
        "params": result.params,
        "schedule": [
            [op.job_id, op.position, op.machine_id, op.start, op.end] for op in result.schedule
        ],
    }


@app.post("/api/gantt")
def gantt(req: GanttRequest) -> Response:
    inst = resolve_instance(req)
    try:
        ops = _parse_schedule(req.schedule, inst)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if req.format == "png":
        png = render_gantt_png(inst, ops, title=f"{inst.name} — Gantt")
        return Response(content=png, media_type="image/png")

    with tempfile.TemporaryDirectory() as tmp:
        gif_path = Path(tmp) / "gantt.gif"
        render_gantt_gif(inst, ops, gif_path, fps=req.fps)
        gif = gif_path.read_bytes()
    return Response(content=gif, media_type="image/gif")


def _parse_schedule(rows: list[list[int]], inst: InstanceData):
    from jssp_workbench.validation import ScheduledOp, validate_schedule

    try:
        ops = [
            ScheduledOp(job_id=r[0], position=r[1], machine_id=r[2], start=r[3], end=r[4])
            for r in rows
        ]
    except (IndexError, TypeError) as exc:
        raise ValueError(
            "schedule rows must be [job_id, position, machine_id, start, end]"
        ) from exc
    errors = validate_schedule(inst, ops)
    if errors:
        raise ValueError(f"schedule is infeasible: {errors[0]}")
    return ops


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    import uvicorn

    uvicorn.run(app, host=host, port=port, log_level="info")
