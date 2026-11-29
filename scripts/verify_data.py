"""Run the full 3-way data verification and write the committed registry.

Leg 1 — OR-Library: sha-pinned fetch of jobshop1.txt, parse all 82 instances,
        semantic matrix comparison against the native bundled instance.
Leg 2 — BKS: for every table entry, load native metadata and cross-check
        (contradictions raise, see jssp_workbench.bks).
Leg 3 — Native: load + validate every bundled instance name.

Artifacts: data/verification/registry.json (committed) + console summary.
Usage: python scripts/verify_data.py
"""

from __future__ import annotations

import json
import sys
import time
from importlib.metadata import version
from pathlib import Path

from jssp_workbench.bks import BKS_TABLE, bks_for
from jssp_workbench.instance_io import (
    ORLIB_JOBSHOP1_SHA256,
    compare_matrices,
    load_jobshop1,
    load_native,
)

REPO = Path(__file__).resolve().parent.parent
REGISTRY = REPO / "data" / "verification" / "registry.json"

NATIVE_NAMES: list[str] = (
    ["ft06", "ft10", "ft20"]
    + [f"abz{i}" for i in range(5, 10)]
    + [f"la{i:02d}" for i in range(1, 41)]
    + [f"orb{i:02d}" for i in range(1, 11)]
    + [f"swv{i:02d}" for i in range(1, 21)]
    + [f"yn{i}" for i in range(1, 5)]
    + [f"ta{i:02d}" for i in range(1, 81)]
)


def main() -> int:
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    instances: dict[str, dict] = {}
    orlib_match = bks_checked = native_ok = 0
    failures: list[str] = []

    # Leg 3 + shared data for legs 1/2: native loads and validation.
    native: dict[str, object] = {}
    for name in NATIVE_NAMES:
        try:
            inst = load_native(name)
            inst.validate()
            native[name] = inst
            instances[name] = {
                "native_ok": True,
                "matrix_hash": inst.matrix_hash(),
                "num_jobs": inst.num_jobs,
                "num_machines": inst.num_machines,
            }
            native_ok += 1
        except Exception as exc:  # noqa: BLE001 — verification must record everything
            failures.append(f"native {name}: {exc}")
            instances[name] = {"native_ok": False, "error": str(exc)}

    # Leg 1: OR-Library semantic comparison.
    orlib: dict = {}
    try:
        orlib = load_jobshop1(REPO / "data" / "cache", sha256=ORLIB_JOBSHOP1_SHA256)
        for name, inst in orlib.items():
            row = instances.setdefault(name, {})
            if name in native:
                match = compare_matrices(inst, native[name])  # type: ignore[arg-type]
                row["orlib_match"] = match
                orlib_match += int(match)
                if not match:
                    failures.append(f"orlib {name}: matrix mismatch vs native")
            else:
                row["orlib_match"] = None  # parsed but no native counterpart
    except Exception as exc:  # noqa: BLE001
        failures.append(f"orlib fetch/parse: {exc}")

    # Leg 2: BKS cross-checks (raises on contradiction).
    for name in BKS_TABLE:
        if name not in native:
            continue
        row = instances.setdefault(name, {})
        try:
            bks = bks_for(name, native_metadata=native[name].metadata)  # type: ignore[union-attr]
            row["bks"] = bks
            bks_checked += 1
        except ValueError as exc:
            failures.append(f"bks {name}: {exc}")

    registry = {
        "generated_utc": started,
        "ortools": version("ortools"),
        "job_shop_lib": version("job-shop-lib"),
        "orlib_jobshop1_sha256": ORLIB_JOBSHOP1_SHA256,
        "summary": {
            "native_instances": len(NATIVE_NAMES),
            "native_ok": native_ok,
            "orlib_parsed": len(orlib),
            "orlib_semantic_match": orlib_match,
            "bks_cross_checked": bks_checked,
            "failures": failures,
        },
        "instances": instances,
    }
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY.write_text(json.dumps(registry, indent=2), encoding="utf-8")

    print(f"native: {native_ok}/{len(NATIVE_NAMES)} OK")
    print(f"orlib: {orlib_match} semantic matches (of parsed)")
    print(f"bks: {bks_checked} cross-checked")
    if failures:
        print("FAILURES:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print(f"registry written: {REGISTRY}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
