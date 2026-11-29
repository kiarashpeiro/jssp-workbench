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
    "swv01": (1407, True, "jjvh archive (Opt.)"),
    "swv02": (1475, True, "jjvh archive (Opt.)"),
    "swv03": (1398, True, "jjvh archive (Opt.)"),
    "swv04": (1464, True, "jjvh archive (Opt.)"),
    "swv05": (1424, True, "jjvh archive (Opt.)"),
    "yn1": (884, True, "jjvh archive"),
    "yn2": (904, False, "jjvh archive (LB 870)"),
    "yn3": (892, False, "jjvh archive (LB 859)"),
    # ta01-ta10 (15x15) are proven optimal (Brinkkoetter et al.; Taillard's
    # best_lb_up.txt lists single LB=UB values; judge-verified 2026-11-29).
    "ta01": (1231, True, "Taillard best_lb_up.txt + jjvh archive (LB=UB)"),
    "ta02": (1244, True, "Taillard best_lb_up.txt + jjvh archive (LB=UB)"),
    "ta03": (1218, True, "Taillard best_lb_up.txt + jjvh archive (LB=UB)"),
    "ta04": (1175, True, "Taillard best_lb_up.txt + jjvh archive (LB=UB)"),
    "ta05": (1224, True, "Taillard best_lb_up.txt + jjvh archive (LB=UB)"),
    "ta06": (1238, True, "Taillard best_lb_up.txt + jjvh archive (LB=UB)"),
    "ta07": (1227, True, "Taillard best_lb_up.txt + jjvh archive (LB=UB)"),
    "ta08": (1217, True, "Taillard best_lb_up.txt + jjvh archive (LB=UB)"),
    "ta09": (1274, True, "Taillard best_lb_up.txt + jjvh archive (LB=UB)"),
    "ta10": (1241, True, "Taillard best_lb_up.txt + jjvh archive (LB=UB)"),
}

# Explicit lower bounds for open instances (used for gap computation).
LOWER_BOUNDS: dict[str, int] = {"yn2": 870, "yn3": 859}


def bks_for(name: str, native_metadata: dict | None = None) -> dict:
    """Resolve BKS for an instance, cross-checking native metadata when present.

    Enforcement (table entry present + native metadata present):
    - ``optimum`` must equal the table's best-known value when the entry is
      marked optimal (a disagreement is a data-quality incident → raises).
    - ``lower_bound`` must not exceed the best-known value (impossible bound).
    - ``upper_bound`` must not be below the best-known value (impossible bound;
      a merely loose/older upper bound is *not* a contradiction and passes).

    ``cross_checked`` is True only when a table entry existed and every present
    native field was compared and found consistent; ``cross_check_fields``
    lists the fields actually compared.
    """
    best, is_optimal, source = None, False, None
    if name in BKS_TABLE:
        best, is_optimal, source = BKS_TABLE[name]
    lower = LOWER_BOUNDS.get(name)
    cross_checked = False
    compared: list[str] = []

    if native_metadata:
        native_opt = native_metadata.get("optimum")
        native_lb = native_metadata.get("lower_bound")
        native_ub = native_metadata.get("upper_bound")
        if best is not None:
            contradictions: list[str] = []
            if native_opt is not None:
                compared.append("optimum")
                if is_optimal and native_opt != best:
                    contradictions.append(f"optimum={native_opt} != best_known={best}")
            if native_lb is not None:
                compared.append("lower_bound")
                if native_lb > best:
                    contradictions.append(f"lower_bound={native_lb} > best_known={best}")
            if native_ub is not None:
                compared.append("upper_bound")
                if native_ub < best:
                    contradictions.append(f"upper_bound={native_ub} < best_known={best}")
            if contradictions:
                raise ValueError(
                    f"BKS mismatch for {name}: " + "; ".join(contradictions)
                )
            cross_checked = True
            if lower is None and native_lb is not None:
                lower = native_lb
        else:
            # No table entry: fall back to native metadata when it proves
            # optimality, and always pass through the native lower bound.
            if native_opt is not None:
                best, is_optimal = native_opt, True
                source = "job_shop_lib 1.7.2 bundled metadata"
                compared.append("optimum")
            if native_lb is not None:
                compared.append("lower_bound")
                lower = native_lb

    return {
        "name": name,
        "best_known": best,
        "is_optimal": is_optimal,
        "lower_bound": lower,
        "source": source,
        "cross_checked": cross_checked,
        "cross_check_fields": compared,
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
