"""Pinned leaderboard: JSONL records that are self-describing and replayable.

Every row carries: the exact software versions, solver parameters, CPU/host
context, git commit, UTC timestamp, instance matrix hash, and (optionally) the
Docker image digest it ran in. Reproducibility contract: given the same row
metadata, re-running the same solver config on the same instance must
reproduce the same makespan (for deterministic solver configs).
"""

from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path

from jssp_workbench.bks import bks_for, gap_to_bks_pct
from jssp_workbench.instance_io import InstanceData

SCHEMA_VERSION = 1


@dataclass
class LeaderboardRecord:
    schema_version: int
    run_id: str
    timestamp_utc: str
    git_commit: str
    instance_name: str
    instance_matrix_hash: str
    num_jobs: int
    num_machines: int
    solver: str
    makespan: int
    status: str
    wall_time_s: float
    best_bound: int | None
    gap_to_bks_pct: float | None
    params: dict = field(default_factory=dict)
    versions: dict = field(default_factory=dict)
    environment: dict = field(default_factory=dict)
    bks: dict = field(default_factory=dict)


def current_git_commit(repo_dir: Path | None = None) -> str:
    """Resolve HEAD commit hash; 'unknown' outside a git repository."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            cwd=repo_dir or Path.cwd(),
            timeout=10,
        )
        return out.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return "unknown"


def capture_environment() -> dict:
    """Host/OS context that materially affects solver runs."""
    return {
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "processor": platform.processor() or platform.machine(),
        "cpu_count": os.cpu_count(),
    }


def make_record(
    instance: InstanceData,
    result,  # SolverResult
    repo_dir: Path | None = None,
    docker_image_digest: str | None = None,
) -> LeaderboardRecord:
    bks = bks_for(instance.name, native_metadata=instance.metadata or None)
    record = LeaderboardRecord(
        schema_version=SCHEMA_VERSION,
        run_id=str(uuid.uuid4()),
        timestamp_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        git_commit=current_git_commit(repo_dir),
        instance_name=instance.name,
        instance_matrix_hash=instance.matrix_hash(),
        num_jobs=instance.num_jobs,
        num_machines=instance.num_machines,
        solver=result.solver,
        makespan=result.makespan,
        status=result.status,
        wall_time_s=round(result.wall_time_s, 4),
        best_bound=result.best_bound,
        gap_to_bks_pct=(
            round(gap, 4) if (gap := gap_to_bks_pct(result.makespan, bks)) is not None else None
        ),
        params=dict(result.params),
        versions=dict(result.versions),
        environment=capture_environment(),
        bks=bks,
    )
    lock_hash = requirements_lock_sha256(repo_dir)
    if lock_hash:
        record.environment["requirements_lock_sha256"] = lock_hash
    if docker_image_digest:
        record.environment["docker_image_digest"] = docker_image_digest
    return record


def requirements_lock_sha256(repo_dir: Path | None = None) -> str | None:
    """sha256 of the committed requirements.lock (ties rows to the pinned env)."""
    base = repo_dir or Path(__file__).resolve().parent.parent.parent
    lock = base / "requirements.lock"
    if not lock.exists():
        return None
    import hashlib

    return hashlib.sha256(lock.read_bytes()).hexdigest()


def append_record(path: Path, record: LeaderboardRecord) -> None:
    """Append one record as a JSON line (JSONL), creating parent dirs."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(asdict(record), separators=(",", ":")) + "\n")


def load_records(path: Path) -> list[dict]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]
