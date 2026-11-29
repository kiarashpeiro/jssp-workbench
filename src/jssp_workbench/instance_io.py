"""Instance loading, parsing, and provenance verification for JSSP benchmarks.

The workbench treats benchmark data as scientific input and verifies it through
three independent legs before use:

1. **OR-Library** (J.E. Beasley, Brunel University): ``jobshop1.txt`` carries 82
   instances (abz5-9, ft06/10/20, la01-40, orb01-10, swv01-20, yn1-4);
   ``jobshop2.txt`` ships a generator + seeds for the 80 Taillard instances.
2. **jobshop.jjvh.nl** — independent mirror with best-known makespans.
3. **Native benchmarks of ``job_shop_lib`` 1.7.2** (MIT): 162 bundled instances
   carrying ``optimum`` / ``lower_bound`` / ``upper_bound`` / ``reference`` metadata.

Verification is *semantic*: instances are compared via their machine and duration
matrices (never via raw file bytes, since sources differ in formatting). The
full three-way comparison runs via ``scripts/verify_data.py``; its output
(``data/verification/registry.json``) is committed as an artifact, and the
OR-Library fetch is integrity-pinned by sha256.

Format notes (verified empirically against the live files):

- OR-Library ``jobshop1.txt``: blocks start with ``instance <name>``; after the
  description, the header line is ``<num_jobs> <num_machines>`` — **jobs first**
  (e.g., la01 = 10 jobs x 5 machines). Operation ``(machine_id duration)`` pairs
  follow for every operation of every job and **may wrap across lines**, so
  parsing is token-stream based, not line based.
- Taillard 1993 raw format: first line ``<num_jobs> <num_machines> <time_unit>
  <upper_bound> <lower_bound>`` — jobs first; then ``(machine_id duration)``
  pairs for every operation of every job.
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

ORLIB_JOBSHOP1_URL = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/jobshop1.txt"
ORLIB_JOBSHOP2_URL = "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/jobshop2.txt"
JJVH_BASE_URL = "http://jobshop.jjvh.nl/index.php"

# Integrity pin for the OR-Library file (sha256 of the file fetched 2026-11-29;
# OR-Library is MIT-licensed, Beasley 2010). fetch_url raises on mismatch.
ORLIB_JOBSHOP1_SHA256 = "7f36d103332f94cfdeb76358e40927a57cfa7a426ebeaabd4de666350c69f028"

ORLIB_FAMILIES: dict[str, int] = {
    "ft": 3,
    "abz": 5,
    "la": 40,
    "orb": 10,
    "swv": 20,
    "yn": 4,
}  # jobshop1.txt instance families and expected counts (82 total)


@dataclass
class InstanceData:
    """A parsed JSSP instance, format-independent.

    ``machines_matrix[j][k]`` is the machine id of job ``j``'s k-th operation and
    ``duration_matrix[j][k]`` its processing duration.

    ``n_machines`` is the total machine count, decoupled from operations-per-job
    (they coincide in classical instances; the machine-split perturbation adds
    machines without adding operations).
    """

    name: str
    machines_matrix: list[list[int]]
    duration_matrix: list[list[int]]
    metadata: dict = field(default_factory=dict)
    n_machines: int | None = None

    @property
    def num_jobs(self) -> int:
        return len(self.duration_matrix)

    @property
    def num_machines(self) -> int:
        if self.n_machines is not None:
            return self.n_machines
        return len(self.machines_matrix[0])

    @property
    def is_classical(self) -> bool:
        """True when every job visits every machine exactly once (classical JSSP)."""
        return all(
            len(set(row)) == self.num_machines and len(row) == self.num_machines
            for row in self.machines_matrix
        )

    def matrix_hash(self) -> str:
        """Stable content hash of the machine+duration matrices (source-agnostic)."""
        payload = json.dumps(
            [self.machines_matrix, self.duration_matrix], separators=(",", ":")
        )
        return hashlib.sha256(payload.encode()).hexdigest()

    def validate(self) -> None:
        """Raise ValueError if the matrices are structurally impossible."""
        if not self.duration_matrix or not self.machines_matrix:
            raise ValueError(f"instance {self.name!r}: empty matrices")
        if len(self.machines_matrix) != self.num_jobs:
            raise ValueError(
                f"instance {self.name!r}: {len(self.machines_matrix)} machine rows "
                f"but {self.num_jobs} duration rows"
            )
        row_len = len(self.machines_matrix[0])
        num_machines = self.num_machines
        for j, (machs, durs) in enumerate(
            zip(self.machines_matrix, self.duration_matrix, strict=True)
        ):
            if len(machs) != row_len or len(durs) != row_len:
                raise ValueError(
                    f"instance {self.name!r}: job {j} has {len(machs)} machines / "
                    f"{len(durs)} durations, expected {row_len} (rows must be rectangular)"
                )
            if len(set(machs)) != len(machs):
                raise ValueError(
                    f"instance {self.name!r}: job {j} visits a machine more than once"
                )
            for mid in machs:
                if not 0 <= mid < num_machines:
                    raise ValueError(
                        f"instance {self.name!r}: job {j} references machine {mid} "
                        f"outside [0, {num_machines})"
                    )
            # NOTE: zero durations are legal in the classical data (orb07 in
            # OR-Library jobshop1.txt ships a 0-duration operation); only
            # negative durations are structurally invalid.
            if any(d < 0 for d in durs):
                raise ValueError(
                    f"instance {self.name!r}: job {j} has negative duration"
                )


def _numeric_line(line: str) -> list[int] | None:
    """Return ints if the line consists purely of integers, else None."""
    stripped = line.strip()
    if not stripped:
        return None
    try:
        return [int(tok) for tok in stripped.split()]
    except ValueError:
        return None


def _matrices_from_pairs(
    pairs: list[int], num_jobs: int, num_machines: int
) -> tuple[list[list[int]], list[list[int]]]:
    """Build (machines, durations) matrices from a flat token stream of pairs."""
    machines: list[list[int]] = []
    durations: list[list[int]] = []
    for j in range(num_jobs):
        start = j * num_machines
        op_pairs = pairs[2 * start : 2 * (start + num_machines)]
        machines.append(op_pairs[0::2])
        durations.append(op_pairs[1::2])
    return machines, durations


def parse_jobshop1(text: str) -> dict[str, InstanceData]:
    """Parse OR-Library ``jobshop1.txt`` content into ``{name: InstanceData}``.

    Header line is ``<num_jobs> <num_machines>`` (jobs first). Operation tokens
    may wrap across lines, so parsing is token-stream based.
    """
    instances: dict[str, InstanceData] = {}
    name: str | None = None
    num_jobs = num_machines = 0
    tokens: list[int] = []

    def flush() -> None:
        nonlocal name, num_jobs, num_machines, tokens
        if name is None:
            return
        expected = num_jobs * num_machines * 2
        if len(tokens) != expected:
            raise ValueError(
                f"instance {name!r}: got {len(tokens)} operation ints, expected {expected}"
            )
        machines, durations = _matrices_from_pairs(tokens, num_jobs, num_machines)
        inst = InstanceData(name=name, machines_matrix=machines, duration_matrix=durations)
        inst.validate()
        instances[name] = inst
        name, tokens = None, []
        num_jobs = num_machines = 0

    for raw in text.splitlines():
        stripped = raw.strip()
        if stripped.lower().startswith("instance"):
            flush()
            name = stripped.split()[-1]
            continue
        if name is None:
            continue
        nums = _numeric_line(raw)
        if nums is None:
            continue
        if num_jobs == 0:
            if len(nums) != 2:
                raise ValueError(
                    f"instance {name!r}: header line must be 'jobs machines'"
                )
            num_jobs, num_machines = nums
        else:
            tokens.extend(nums)
            if len(tokens) >= num_jobs * num_machines * 2:
                flush()
    flush()
    return instances


def parse_taillard(text: str, name: str = "") -> InstanceData:
    """Parse a Taillard-format instance, auto-detecting the two variants in the wild:

    - **Native** (mistic.heig-vd.ch/taillard, jjvh ``specification=taillard``):
      header ``<jobs> <machines> <time_seed> <machine_seed> <ub> <lb>`` (6 ints),
      then a ``Times`` duration matrix, then a ``Machines`` matrix with
      **1-based** machine ids, which are converted to 0-based on load.
    - **Standard pairs** (OR-Library style, jjvh ``specification=standard``):
      header ``<jobs> <machines> <time_unit> <ub> <lb>`` (5 ints), then
      ``(machine_id duration)`` pairs per operation with **0-based** machine ids.
    """
    lines = [ln for ln in text.splitlines() if not ln.lstrip().startswith("#")]
    header_idx: int | None = None
    header: list[int] = []
    for i, raw in enumerate(lines):
        nums = _numeric_line(raw)
        if nums is not None:
            if len(nums) not in (5, 6):
                raise ValueError(
                    f"Taillard header must have 5 ints (pairs variant) or 6 ints "
                    f"(native variant), got {len(nums)}"
                )
            header_idx = i
            header = nums
            break
    if header_idx is None:
        raise ValueError("no Taillard header line found")

    cursor = header_idx + 1

    def collect_tokens(count: int) -> list[int]:
        """Read the next ``count`` integers, resuming from the previous call's cursor."""
        nonlocal cursor
        tokens: list[int] = []
        while cursor < len(lines) and len(tokens) < count:
            nums = _numeric_line(lines[cursor])
            cursor += 1
            if nums is None:
                continue
            tokens.extend(nums)
            if len(tokens) > count:
                raise ValueError(
                    f"Taillard instance: token stream overran expected {count} ints"
                )
        if len(tokens) < count:
            raise ValueError(
                f"Taillard instance ended early: got {len(tokens)} ints, expected {count}"
            )
        return tokens

    if len(header) == 6:
        jobs, machines, time_seed, machine_seed, ub, lb = header
        durations_flat = collect_tokens(jobs * machines)
        machines_flat = collect_tokens(jobs * machines)
        if any(mid < 1 or mid > machines for mid in machines_flat):
            raise ValueError("native Taillard Machines matrix has out-of-range 1-based ids")
        durations = [
            durations_flat[j * machines : (j + 1) * machines] for j in range(jobs)
        ]
        machines_m = [
            [machines_flat[j * machines + k] - 1 for k in range(machines)]
            for j in range(jobs)
        ]
        metadata = {
            "upper_bound": ub,
            "lower_bound": lb,
            "time_seed": time_seed,
            "machine_seed": machine_seed,
            "source_format": "taillard-native",
        }
    else:
        jobs, machines, _unit, ub, lb = header
        tokens = collect_tokens(jobs * machines * 2)
        machines_m, durations = _matrices_from_pairs(tokens, jobs, machines)
        metadata = {"upper_bound": ub, "lower_bound": lb, "source_format": "taillard-pairs"}

    inst = InstanceData(
        name=name, machines_matrix=machines_m, duration_matrix=durations, metadata=metadata
    )
    inst.validate()
    return inst


def taillard_to_text(instance: InstanceData) -> str:
    """Serialize to Taillard 1993 raw format (round-trips with :func:`parse_taillard`)."""
    n, m = instance.num_jobs, instance.num_machines
    ub = instance.metadata.get("upper_bound", 0)
    lb = instance.metadata.get("lower_bound", 0)
    lines = [f"{n} {m} 1 {ub} {lb}"]
    for machs, durs in zip(instance.machines_matrix, instance.duration_matrix, strict=True):
        lines.append("  ".join(f"{mid} {d}" for mid, d in zip(machs, durs, strict=True)))
    return "\n".join(lines) + "\n"


def load_native(name: str) -> InstanceData:
    """Load a bundled benchmark instance via ``job_shop_lib`` (verification leg 3)."""
    from job_shop_lib.benchmarking import load_benchmark_instance

    jsi = load_benchmark_instance(name)
    return InstanceData(
        name=name,
        machines_matrix=jsi.machines_matrix,
        duration_matrix=jsi.duration_matrix,
        metadata=dict(jsi.metadata),
    )


def fetch_url(
    url: str, cache_path: Path, timeout: int = 60, expected_sha256: str | None = None
) -> Path:
    """Download ``url`` into ``cache_path`` (skips re-download when present).

    When ``expected_sha256`` is given, the cached/downloaded bytes are verified
    against it (integrity pin for provenance-critical sources).
    """
    if cache_path.exists():
        data = cache_path.read_bytes()
    else:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "jssp-workbench/0.1"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                raise RuntimeError(f"HTTP {resp.status} for {url}")
            data = resp.read()
        cache_path.write_bytes(data)
    if expected_sha256 is not None:
        if hashlib.sha256(data).hexdigest() != expected_sha256:
            raise RuntimeError(
                f"integrity check failed for {url}: content does not match the "
                f"pinned sha256; the source may have changed or been tampered with"
            )
    return cache_path


def load_jobshop1(
    cache_dir: Path, url: str = ORLIB_JOBSHOP1_URL, sha256: str = ORLIB_JOBSHOP1_SHA256
) -> dict[str, InstanceData]:
    """Fetch (or reuse cached) ``jobshop1.txt`` — sha256-pinned — and parse it."""
    path = fetch_url(url, cache_dir / "jobshop1.txt", expected_sha256=sha256)
    return parse_jobshop1(path.read_text(encoding="utf-8"))


def compare_matrices(a: InstanceData, b: InstanceData) -> bool:
    """Semantic equality of two parsed instances (order-preserving matrix equality)."""
    return a.matrix_hash() == b.matrix_hash()
