# DN feature ablation (v4, validation; seeds [11])

| Variant | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| full | 2.074 | 2.623 | 3.124 | 3.690 | 4.181 |
| no_upwind | 2.077 | 2.628 | 3.136 | 3.684 | 4.201 |
| no_delay | 2.059 | 2.611 | 3.130 | 3.689 | 4.186 |
| no_normal | 2.081 | 2.616 | 3.141 | 3.682 | 4.203 |
| anchor_only | 2.084 | 2.630 | 3.155 | 3.688 | 4.212 |
| no_anchor_dep | 2.077 | 2.621 | 3.125 | 3.690 | 4.185 |

no_upwind − full: 1 h +0.003 (tie), 3 h +0.005 (tie), 6 h +0.012 (tie), 12 h -0.005 (tie), 24 h +0.020 (tie)

no_delay − full: 1 h -0.014 (better), 3 h -0.011 (tie), 6 h +0.006 (tie), 12 h -0.000 (tie), 24 h +0.005 (tie)

no_normal − full: 1 h +0.007 (tie), 3 h -0.006 (tie), 6 h +0.016 (tie), 12 h -0.008 (tie), 24 h +0.022 (tie)

anchor_only − full: 1 h +0.011 (worse), 3 h +0.008 (tie), 6 h +0.031 (tie), 12 h -0.002 (tie), 24 h +0.030 (tie)

no_anchor_dep − full: 1 h +0.003 (tie), 3 h -0.002 (tie), 6 h +0.000 (tie), 12 h -0.000 (tie), 24 h +0.004 (tie)
