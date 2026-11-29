"""Hermetic tests for instance parsing (no network; network checks live in scripts/)."""

from pathlib import Path

import pytest

from jssp_workbench.instance_io import (
    InstanceData,
    compare_matrices,
    load_native,
    parse_jobshop1,
    parse_taillard,
    taillard_to_text,
)

# Excerpt of the OR-Library jobshop1.txt ft06 block (Muth & Thompson 1963; fetched
# from people.brunel.ac.uk/~mastjjb/jeb/orlib/files/jobshop1.txt on 2026-11-29).
JOBSHOP1_FT06_BLOCK = """
 instance ft06
 +++++++++++++++++++++++++++++
 Fisher and Thompson 6x6 instance, alternate name (mt06)
 6 6
 2  1  0  3  1  6  3  7  5  3  4  6
 1  8  2  5  4 10  5 10  0 10  3  4
 2  5  3  4  5  8  0  9  1  1  4  7
 1  5  0  5  2  5  3  3  4  8  5  9
 2  9  1  3  4  5  5  4  0  3  3  1
 1  3  3  3  5  9  0 10  4  4  2  1
 +++++++++++++++++++++++++++++
"""

# Real la01 block from OR-Library jobshop1.txt (Lawrence 1984, setf1):
# header "10 5" = 10 jobs x 5 machines.
JOBSHOP1_LA01_BLOCK = """
 instance la01
 Lawrence 10x5 instance (Table 3, instance 1); also called (setf1) or (F1)
 10 5
 1 21 0 53 4 95 3 55 2 34
 0 21 3 52 4 16 2 26 1 71
 3 39 4 98 1 42 2 31 0 12
 1 77 0 55 4 79 2 66 3 77
 0 83 3 34 2 64 1 19 4 37
 1 54 2 43 4 79 0 92 3 62
 3 69 4 77 1 87 2 87 0 93
 2 38 0 60 1 41 3 24 4 83
 3 17 1 49 4 25 0 44 2 98
 4 77 3 79 2 43 1 75 0 96
"""


def test_parse_jobshop1_ft06_matches_native() -> None:
    parsed = parse_jobshop1(JOBSHOP1_FT06_BLOCK)
    ours = parsed["ft06"]
    native = load_native("ft06")
    assert compare_matrices(ours, native), "jobshop1.txt ft06 != job_shop_lib bundled ft06"
    assert native.metadata["optimum"] == 55


def test_parse_jobshop1_la01_matches_native() -> None:
    parsed = parse_jobshop1(JOBSHOP1_LA01_BLOCK)
    la01 = parsed["la01"]
    assert la01.num_jobs == 10
    assert la01.num_machines == 5
    assert compare_matrices(la01, load_native("la01"))


def test_jobshop1_header_is_jobs_first() -> None:
    la01 = parse_jobshop1(JOBSHOP1_LA01_BLOCK)["la01"]
    assert la01.machines_matrix[0] == [1, 0, 4, 3, 2]
    assert la01.duration_matrix[0] == [21, 53, 95, 55, 34]


def test_jobshop1_handles_wrapped_rows() -> None:
    """abz7 in the wild wraps operation tokens across lines; parser must not care."""
    ft06 = parse_jobshop1(JOBSHOP1_FT06_BLOCK)["ft06"]
    all_pairs = []
    for machs, durs in zip(ft06.machines_matrix, ft06.duration_matrix, strict=True):
        for mid, d in zip(machs, durs, strict=True):
            all_pairs.extend([mid, d])
    one_line = " instance ft06\n 6 6\n " + " ".join(map(str, all_pairs)) + "\n"
    assert compare_matrices(parse_jobshop1(one_line)["ft06"], ft06)


def test_jobshop1_rejects_truncated_block() -> None:
    lines = JOBSHOP1_FT06_BLOCK.splitlines()
    without_row = [ln for ln in lines if not ln.startswith(" 2  9  1  3")]  # drop job 4
    with pytest.raises(ValueError, match="operation ints"):
        parse_jobshop1("\n".join(without_row))


def test_orb07_zero_duration_quirk_is_accepted() -> None:
    """orb07 (OR-Library) ships a 0-duration operation; it must parse cleanly."""
    block = """
 instance orb07
 +++++++++++++++++++++++++++++
 doomed 10x10 instance from Monika (MON1)
 10 10
 0 32 1 14 2 15 3 37 4 18 5 43 6 19 7 27 8 28 9 31
 0  8 3 12 4 49 8 24 9 52 6 19 7 23 5 19 2 17 1 32
 0 25 7 19 3 27 2 45 6 21 4 15 1 13 5 16 8 43 9 19
 0 24 1 18 3 41 8 29 5 14 2 17 4 23 7 15 6 18 9 23
 0 27 6 29 1 39 3 21 5 15 2 15 9 25 7 26 8 44 4 20
 4 17 0 15 6 51 8 17 2 46 3 16 9 33 7 25 5 30 1 25
 4 15 3 31 0 25 9 12 2 13 1 51 8 19 7 21 6 12 5 26
 4  8 6 29 9 25 3 15 8 17 2 22 7 32 5 20 0 11 1 28
 2 41 6 10 8 32 7  5 4 21 9 59 3 26 1 10 5 16 0 29
 2 20 9  7 5 44 8 22 6 33 3 25 7 29 4 12 1 14 0  0
 +++++++++++++++++++++++++++++
"""
    orb07 = parse_jobshop1(block)["orb07"]
    assert orb07.duration_matrix[9][-1] == 0
    orb07.validate()


def test_taillard_roundtrip_against_job_shop_lib(tmp_path: Path) -> None:
    """Our Taillard parser and job_shop_lib's must agree, byte-format aside."""
    native = load_native("la01")
    text = taillard_to_text(native)
    path = tmp_path / "la01.txt"
    path.write_text(text, encoding="utf-8")

    ours = parse_taillard(text, name="la01")
    assert compare_matrices(ours, native)

    from job_shop_lib import JobShopInstance

    theirs = JobShopInstance.from_taillard_file(path)
    assert theirs.machines_matrix == ours.machines_matrix
    assert theirs.duration_matrix == ours.duration_matrix


def test_taillard_header_is_jobs_first() -> None:
    # la01 = 10 jobs x 5 machines -> Taillard header must start "10 5".
    text = taillard_to_text(load_native("la01"))
    assert text.splitlines()[0].split()[:2] == ["10", "5"]


def test_taillard_rejects_bad_header() -> None:
    with pytest.raises(ValueError):
        parse_taillard("6 6\n0 3 1 6\n")


def test_taillard_native_format_with_1_based_machines() -> None:
    """Native variant (mistic.heig-vd.ch): 6-int header, Times then Machines matrix.

    Uses ft06 converted to native layout; machine ids are 1-based in the file.
    """
    native = load_native("ft06")
    lines = [f"{native.num_jobs} {native.num_machines} 1 1 55 55"]
    for row in native.duration_matrix:
        lines.append(" ".join(map(str, row)))
    for row in native.machines_matrix:
        lines.append(" ".join(str(mid + 1) for mid in row))  # 1-based
    text = "\n".join(lines) + "\n"

    parsed = parse_taillard(text, name="ft06-native")
    assert compare_matrices(parsed, native)
    assert parsed.metadata["source_format"] == "taillard-native"
    assert parsed.metadata["upper_bound"] == 55


def test_matrix_hash_stability() -> None:
    inst = load_native("ft06")
    again = InstanceData(
        name="ft06",
        machines_matrix=[row[:] for row in inst.machines_matrix],
        duration_matrix=[row[:] for row in inst.duration_matrix],
    )
    assert inst.matrix_hash() == again.matrix_hash()


def test_validate_rejects_out_of_range_machine() -> None:
    bad = InstanceData(name="bad", machines_matrix=[[7]], duration_matrix=[[3]])
    with pytest.raises(ValueError, match="outside"):
        bad.validate()


CACHED_JOBSHOP1 = Path("data/cache/jobshop1.txt")


@pytest.mark.skipif(not CACHED_JOBSHOP1.exists(), reason="jobshop1.txt not cached locally")
def test_parse_full_jobshop1_cached_file() -> None:
    instances = parse_jobshop1(CACHED_JOBSHOP1.read_text(encoding="utf-8"))
    assert len(instances) == 82
    for prefix, count in {"ft": 3, "abz": 5, "la": 40, "orb": 10, "swv": 20, "yn": 4}.items():
        found = [n for n in instances if n.startswith(prefix)]
        assert len(found) == count, f"family {prefix}: found {found}"
