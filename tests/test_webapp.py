"""End-to-end web API tests (FastAPI TestClient, no real server)."""

import pytest
from fastapi.testclient import TestClient

from jssp_workbench.instance_io import load_native, taillard_to_text
from jssp_workbench.solvers import solve_with_rule
from jssp_workbench.webapp.main import app

client = TestClient(app)


def test_index_serves_html() -> None:
    resp = client.get("/")
    assert resp.status_code == 200
    assert "JSSP Workbench" in resp.text
    assert resp.headers["content-type"].startswith("text/html")


def test_instances_list_contains_ft06() -> None:
    resp = client.get("/api/instances")
    assert resp.status_code == 200
    assert "ft06" in resp.json()["instances"]


def test_race_ft06_with_cp_sat() -> None:
    resp = client.post(
        "/api/race", json={"instance_name": "ft06", "time_limit_s": 10}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["instance"]["num_jobs"] == 6
    assert len(data["results"]) == 3
    solvers = {r["solver"] for r in data["results"]}
    assert solvers == {"spt@giffler-thompson", "mwkr@giffler-thompson",
                       "cp-sat(w=1,seed=1)"}
    cp = next(r for r in data["results"] if r["solver"].startswith("cp-sat"))
    assert cp["status"] == "OPTIMAL"
    assert cp["makespan"] == 55
    assert data["best_solver"] in solvers
    for r in data["results"]:
        assert len(r["schedule"]) == 36
        assert r["versions"]["job_shop_lib"] == "1.7.2"


def test_race_with_taillard_upload() -> None:
    text = taillard_to_text(load_native("ft06"))
    resp = client.post("/api/race", json={"upload_text": text, "time_limit_s": 5})
    assert resp.status_code == 200
    data = resp.json()
    assert data["instance"]["name"] == "uploaded"
    assert data["instance"]["num_jobs"] == 6


def test_race_rejects_garbage_upload() -> None:
    resp = client.post("/api/race", json={"upload_text": "hello world not numbers"})
    assert resp.status_code == 400


def test_race_rejects_unknown_rule() -> None:
    resp = client.post("/api/race", json={"instance_name": "ft06", "rules": ["nonsense"]})
    assert resp.status_code == 400


def test_gantt_png_roundtrip() -> None:
    inst = load_native("ft06")
    ops = solve_with_rule(inst, "spt").schedule
    rows = [[o.job_id, o.position, o.machine_id, o.start, o.end] for o in ops]
    resp = client.post("/api/gantt", json={"instance_name": "ft06", "schedule": rows})
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "image/png"
    assert resp.content[:8] == b"\x89PNG\r\n\x1a\n"


@pytest.mark.slow
def test_gantt_gif_roundtrip() -> None:
    inst = load_native("ft06")
    ops = solve_with_rule(inst, "spt").schedule
    rows = [[o.job_id, o.position, o.machine_id, o.start, o.end] for o in ops]
    resp = client.post(
        "/api/gantt", json={"instance_name": "ft06", "schedule": rows, "format": "gif"}
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "image/gif"
    assert resp.content[:6] == b"GIF89a"


def test_gantt_rejects_infeasible_schedule() -> None:
    inst = load_native("ft06")
    ops = solve_with_rule(inst, "spt").schedule
    rows = [[o.job_id, o.position, o.machine_id, o.start, o.end] for o in ops]
    rows.append(rows[0])  # duplicate operation
    resp = client.post("/api/gantt", json={"instance_name": "ft06", "schedule": rows})
    assert resp.status_code == 400
    assert "infeasible" in resp.json()["detail"].lower()


def test_race_orb07_upload_with_zero_duration_ops() -> None:
    """P0 regression: the race API must survive a zero-duration instance."""
    from jssp_workbench.instance_io import load_native, taillard_to_text

    text = taillard_to_text(load_native("orb07"))
    resp = client.post("/api/race", json={"upload_text": text, "with_cp_sat": False})
    assert resp.status_code == 200
    data = resp.json()
    assert {r["solver"] for r in data["results"]} == {
        "spt@giffler-thompson",
        "mwkr@giffler-thompson",
    }


def test_race_rejects_empty_selection() -> None:
    resp = client.post(
        "/api/race",
        json={"instance_name": "ft06", "rules": [], "with_cp_sat": False},
    )
    assert resp.status_code == 400
    assert "at least one solver" in resp.json()["detail"]


def test_race_rejects_oversized_upload() -> None:
    resp = client.post("/api/race", json={"upload_text": "1 1\n0 1\n" * 100_000})
    assert resp.status_code == 413
