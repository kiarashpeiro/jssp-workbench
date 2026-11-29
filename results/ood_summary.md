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
| spt@giffler-thompson | util-all-1.1 | utilization | 6 | 887.3 | 0.1013 |
| spt@giffler-thompson | util-m0-1.2 | utilization | 6 | 818.7 | 0.02063 |

## One-sample Wilcoxon signed-rank on paired deltas (H0: median delta = 0)

| solver | condition | n | statistic | p_value | effect_size | median_delta |
| --- | --- | --- | --- | --- | --- | --- |
| cp-sat(w=1,seed=1) | util-all-1.1 | 6 | 0 | 0.03125 | 1 | 0.1029 |
| cp-sat(w=1,seed=1) | util-m0-1.2 | 6 | 0 | 0.03125 | 1 | 0.0976 |
| cp-sat(w=1,seed=1) | split-0.5 | 4 | 0 | 0.125 | -1 | -0.02712 |
| cp-sat(w=1,seed=1) | breakdown-0.03 | 6 | 0 | 0.03125 | 1 | 0.1091 |
| cp-sat(w=1,seed=1) | breakdown-0.05 | 6 | 0 | 0.03125 | 1 | 0.2382 |
| cp-sat(w=1,seed=1) | breakdown-0.07 | 6 | 0 | 0.03125 | 1 | 0.2998 |
| mwkr@giffler-thompson | util-all-1.1 | 6 | 0 | 0.03125 | 1 | 0.101 |
| mwkr@giffler-thompson | util-m0-1.2 | 6 | 2 | 0.09375 | 0.8095 | 0.02326 |
| mwkr@giffler-thompson | split-0.5 | 5 | 0 | 0.0625 | -1 | -0.02203 |
| mwkr@giffler-thompson | breakdown-0.03 | 6 | 0 | 0.03125 | 1 | 0.12 |
| mwkr@giffler-thompson | breakdown-0.05 | 6 | 0 | 0.03125 | 1 | 0.1663 |
| mwkr@giffler-thompson | breakdown-0.07 | 6 | 0 | 0.03125 | 1 | 0.2595 |
| spt@giffler-thompson | util-all-1.1 | 6 | 0 | 0.03125 | 1 | 0.1005 |
| spt@giffler-thompson | util-m0-1.2 | 5 | 6 | 0.8125 | 0.2 | 0.01137 |
| spt@giffler-thompson | split-0.5 | 6 | 3 | 0.1562 | -0.7143 | -0.1361 |
| spt@giffler-thompson | breakdown-0.03 | 5 | 3 | 0.3125 | 0.6 | 0.04651 |
| spt@giffler-thompson | breakdown-0.05 | 6 | 0 | 0.03125 | 1 | 0.1441 |
| spt@giffler-thompson | breakdown-0.07 | 5 | 0 | 0.0625 | 1 | 0.1488 |

Effect size is the matched-pairs rank-biserial correlation (positive = degradation).
