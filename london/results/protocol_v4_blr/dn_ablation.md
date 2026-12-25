# DN feature ablation (v4_blr, validation; seeds [11, 23, 37])

| Variant | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| full | 7.152 | 8.453 | 9.266 | 9.899 | 10.377 |
| no_upwind | 7.147 | 8.436 | 9.269 | 9.883 | 10.373 |
| no_delay | 7.141 | 8.442 | 9.275 | 9.917 | 10.372 |
| no_normal | 7.157 | 8.470 | 9.282 | 9.915 | 10.361 |
| anchor_only | 7.181 | 8.502 | 9.321 | 9.952 | 10.393 |
| no_anchor_dep | 7.219 | 8.590 | 9.461 | 10.003 | 10.414 |

no_upwind − full: 1 h -0.005 (tie), 3 h -0.017 (tie), 6 h +0.003 (tie), 12 h -0.016 (tie), 24 h -0.005 (tie)

no_delay − full: 1 h -0.011 (tie), 3 h -0.011 (tie), 6 h +0.009 (tie), 12 h +0.018 (tie), 24 h -0.006 (tie)

no_normal − full: 1 h +0.005 (tie), 3 h +0.017 (tie), 6 h +0.016 (tie), 12 h +0.016 (tie), 24 h -0.016 (tie)

anchor_only − full: 1 h +0.029 (worse), 3 h +0.049 (worse), 6 h +0.055 (worse), 12 h +0.053 (worse), 24 h +0.016 (tie)

no_anchor_dep − full: 1 h +0.068 (worse), 3 h +0.137 (worse), 6 h +0.195 (worse), 12 h +0.104 (tie), 24 h +0.036 (tie)
