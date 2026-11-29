# OOD evaluation — summary

Instances: ft06, la01, la02, la03, la04, la05  ·  Conditions: 7  ·  Records: 126  ·  Solver time limits: CP-SAT 10 s / 1 worker / seed 1

## Mean makespan and mean paired degradation vs baseline

| solver | condition | condition_kind | n | mean_makespan | mean_delta_vs_baseline |
| --- | --- | --- | --- | --- | --- |
| cp-sat(w=1,seed=1) | baseline | baseline | 6 | 526 | 0 |
| cp-sat(w=1,seed=1) | breakdown-0.03 | breakdown | 6 | 590 | 0.1198 |
| cp-sat(w=1,seed=1) | breakdown-0.05 | breakdown | 6 | 645.2 | 0.2058 |
| cp-sat(w=1,seed=1) | breakdown-0.07 | breakdown | 6 | 673.8 | 0.2637 |
| cp-sat(w=1,seed=1) | split-0.5 | machine-split | 6 | 500.8 | -0.04783 |
| cp-sat(w=1,seed=1) | util-all-1.1 | utilization | 6 | 579.5 | 0.1055 |
| cp-sat(w=1,seed=1) | util-m0-1.2 | utilization | 6 | 590.5 | 0.1133 |
| mwkr@giffler-thompson | baseline | baseline | 6 | 634 | 0 |
| mwkr@giffler-thompson | breakdown-0.03 | breakdown | 6 | 728.8 | 0.1361 |
| mwkr@giffler-thompson | breakdown-0.05 | breakdown | 6 | 728 | 0.1493 |
| mwkr@giffler-thompson | breakdown-0.07 | breakdown | 6 | 773.8 | 0.2597 |
| mwkr@giffler-thompson | split-0.5 | machine-split | 6 | 606 | -0.04473 |
| mwkr@giffler-thompson | util-all-1.1 | utilization | 6 | 697.2 | 0.1058 |
| mwkr@giffler-thompson | util-m0-1.2 | utilization | 6 | 667.3 | 0.05306 |
| spt@giffler-thompson | baseline | baseline | 6 | 806.3 | 0 |
| spt@giffler-thompson | breakdown-0.03 | breakdown | 6 | 872.2 | 0.07249 |
| spt@giffler-thompson | breakdown-0.05 | breakdown | 6 | 925 | 0.1326 |
| spt@giffler-thompson | breakdown-0.07 | breakdown | 6 | 950 | 0.1612 |
| spt@giffler-thompson | split-0.5 | machine-split | 6 | 729.8 | -0.09564 |
| spt@giffler-thompson | util-all-1.1 | utilization | 6 | 888.2 | 0.1022 |
| spt@giffler-thompson | util-m0-1.2 | utilization | 6 | 818.7 | 0.02063 |

## One-sample Wilcoxon signed-rank on paired deltas (H0: median delta = 0)

Paired n = 6 per row; p-values are Holm-Bonferroni corrected across the 18 tests in this family. With n this small, treat all p-values as exploratory and read effect sizes alongside them.

| solver | condition | n | statistic | p_value | effect_size | median_delta | p_holm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| cp-sat(w=1,seed=1) | util-all-1.1 | 6 | 0 | 0.03125 | 1 | 0.1026 | 0.5625 |
| cp-sat(w=1,seed=1) | util-m0-1.2 | 6 | 0 | 0.03125 | 1 | 0.09613 | 0.5625 |
| cp-sat(w=1,seed=1) | split-0.5 | 4 | 0 | 0.125 | -1 | -0.03174 | 0.5625 |
| cp-sat(w=1,seed=1) | breakdown-0.03 | 6 | 0 | 0.03125 | 1 | 0.09755 | 0.5625 |
| cp-sat(w=1,seed=1) | breakdown-0.05 | 6 | 0 | 0.03125 | 1 | 0.2309 | 0.5625 |
| cp-sat(w=1,seed=1) | breakdown-0.07 | 6 | 0 | 0.03125 | 1 | 0.273 | 0.5625 |
| mwkr@giffler-thompson | util-all-1.1 | 6 | 0 | 0.03125 | 1 | 0.1008 | 0.5625 |
| mwkr@giffler-thompson | util-m0-1.2 | 6 | 2 | 0.09375 | 0.8095 | 0.02025 | 0.5625 |
| mwkr@giffler-thompson | split-0.5 | 5 | 0 | 0.0625 | -1 | -0.02826 | 0.5625 |
| mwkr@giffler-thompson | breakdown-0.03 | 6 | 0 | 0.03125 | 1 | 0.1123 | 0.5625 |
| mwkr@giffler-thompson | breakdown-0.05 | 6 | 0 | 0.03125 | 1 | 0.1521 | 0.5625 |
| mwkr@giffler-thompson | breakdown-0.07 | 6 | 0 | 0.03125 | 1 | 0.2473 | 0.5625 |
| spt@giffler-thompson | util-all-1.1 | 6 | 0 | 0.03125 | 1 | 0.1018 | 0.5625 |
| spt@giffler-thompson | util-m0-1.2 | 5 | 6 | 0.8125 | 0.2 | 0.005687 | 0.8125 |
| spt@giffler-thompson | split-0.5 | 6 | 3 | 0.1562 | -0.7143 | -0.1458 | 0.5625 |
| spt@giffler-thompson | breakdown-0.03 | 5 | 3 | 0.3125 | 0.6 | 0.03513 | 0.625 |
| spt@giffler-thompson | breakdown-0.05 | 6 | 0 | 0.03125 | 1 | 0.1172 | 0.5625 |
| spt@giffler-thompson | breakdown-0.07 | 5 | 0 | 0.0625 | 1 | 0.1218 | 0.5625 |

Effect size is the matched-pairs rank-biserial correlation (positive = degradation).
