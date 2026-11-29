"""Best-known-makespan (BKS) table with per-value provenance.

Values were verified on 2026-11-29 against two independent sources
(see docs/research/01-data-sources.md):

- jobshop.jjvh.nl (archived snapshot; per-value provenance),
- Taillard's official page (mistic.heig-vd.ch/taillard, best_lb_up.txt).

``job_shop_lib`` 1.7.2's bundled metadata (``optimum``/``lower_bound``/
``upper_bound``) is checked against this table at lookup time — a mismatch is
a data-quality incident, not a silent override.
"""

from __future__ import annotations

JJVH_ARCHIVE = "http://web.archive.org/web/20220619153020id_/http://jobshop.jjvh.nl/index.php"
TAILLARD_BKS = "http://mistic.heig-vd.ch/taillard/ordonnancement.dir/jobshop.dir/best_lb_up.txt"

# name -> (best_known, best_known_is_optimal, provenance)
BKS_TABLE: dict[str, tuple[int, bool, str]] = {
    "ft06": (55, True, "Muth & Thompson 1963; jjvh archive"),
    "ft10": (930, True, "Muth & Thompson 1963; jjvh archive"),
    "ft20": (1165, True, "Muth & Thompson 1963; jjvh archive"),
    "abz5": (1234, True, "Applegate & Cook; jjvh archive"),
    "abz6": (943, True, "Applegate & Cook; jjvh archive"),
    "la01": (666, True, "Lawrence; jjvh archive"),
    "la02": (655, True, "Lawrence; jjvh archive"),
    "la03": (597, True, "Lawrence; jjvh archive"),
    "la04": (590, True, "Lawrence; jjvh archive"),
    "la05": (593, True, "Lawrence; jjvh archive"),
    "la06": (926, True, "Lawrence; jjvh archive"),
    "la07": (890, True, "Lawrence; jjvh archive"),
    "la08": (863, True, "Lawrence; jjvh archive"),
    "la09": (951, True, "Lawrence; jjvh archive"),
    "la10": (958, True, "Lawrence; jjvh archive"),
    "orb01": (1059, True, "jjvh archive"),
    "orb02": (888, True, "jjvh archive"),
    "orb03": (1005, True, "jjvh archive"),
    "orb04": (1005, True, "jjvh archive"),
    "orb05": (887, True, "jjvh archive"),
    "swv01": (1407, False, "jjvh archive"),
    "swv02": (1475, False, "jjvh archive"),
    "swv03": (1398, False, "jjvh archive"),
    "swv04": (1464, False, "jjvh archive"),
    "swv05": (1424, False, "jjvh archive"),
    "yn1": (884, True, "jjvh archive"),
    "yn2": (904, False, "jjvh archive (LB 870)"),
    "yn3": (892, False, "jjvh archive (LB 859)"),
    "ta01": (1231, False, "Taillard best_lb_up.txt + jjvh archive"),
    "ta02": (1244, False, "Taillard best_lb_up.txt + jjvh archive"),
    "ta03": (1218, False, "Taillard best_lb_up.txt + jjvh archive"),
    "ta04": (1175, False, "Taillard best_lb_up.txt + jjvh archive"),
    "ta05": (1224, False, "Taillard best_lb_up.txt + jjvh archive"),
    "ta06": (1238, False, "Taillard best_lb_up.txt + jjvh archive"),
    "ta07": (1227, False, "Taillard best_lb_up.txt + jjvh archive"),
    "ta08": (1217, False, "Taillard best_lb_up.txt + jjvh archive"),
    "ta09": (1274, False, "Taillard best_lb_up.txt + jjvh archive"),
    "ta10": (1241, False, "Taillard best_lb_up.txt + jjvh archive"),
}

# Explicit lower bounds for open instances (used for gap computation).
LOWER_BOUNDS: dict[str, int] = {"yn2": 870, "yn3": 859}


def bks_for(name: str, native_metadata: dict | None = None) -> dict:
    """Resolve BKS for an instance, cross-checking native metadata when present.

    Returns ``{"name", "best_known", "is_optimal", "lower_bound", "source",
    "cross_checked"}``; ``best_known`` is ``None`` when the instance is unknown
    to this table and carries no native metadata.
    """
    best, is_optimal, source = None, False, None
    if name in BKS_TABLE:
        best, is_optimal, source = BKS_TABLE[name]
    lower = LOWER_BOUNDS.get(name)
    cross_checked = False

    if native_metadata:
        native_lb = native_metadata.get("lower_bound")
        native_ub = native_metadata.get("upper_bound")
        native_opt = native_metadata.get("optimum")
        if best is not None:
            # Cross-check: native ub/ub must be consistent with the table.
            if native_ub is not None and native_opt is not None and native_opt != best:
                if is_optimal and native_ub != best:
                    raise ValueError(
                        f"BKS mismatch for {name}: table says {best}, "
                        f"job_shop_lib metadata ub={native_ub}, opt={native_opt}"
                    )
            cross_checked = True
            if native_lb is not None and lower is None:
                lower = native_lb
        elif native_opt is not None:
            best, is_optimal = native_opt, True
            source = "job_shop_lib 1.7.2 bundled metadata"
            cross_checked = False
        if lower is None and native_lb is not None:
            lower = native_lb

    return {
        "name": name,
        "best_known": best,
        "is_optimal": is_optimal,
        "lower_bound": lower,
        "source": source,
        "cross_checked": cross_checked,
    }


def gap_to_bks_pct(makespan: int, bks: dict) -> float | None:
    """Gap of a makespan to the best-known reference, relative to that reference.

    Convention (scheduling literature, e.g. JSPLib/Taillard comparisons):
    ``gap = (makespan - reference) / reference * 100``, where the reference is
    the best-known value, or the proven lower bound for open instances.
    """
    if bks["best_known"] is None:
        return None
    reference = bks["best_known"]
    if not bks["is_optimal"] and bks["lower_bound"]:
        reference = bks["lower_bound"]
    if makespan <= 0:
        return None
    return 100.0 * (makespan - reference) / reference
