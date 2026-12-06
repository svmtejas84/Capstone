# London protocol v1 analysis (test)

Differences are A minus B in MAE (µg/m³); negative means A is better. 95% CI from 7-day block bootstrap; p from 7-day sign-flip test, Holm-adjusted within each family.

## verdict

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | graph/original ensemble | ridge | 2.097 | 2.276 | -0.179 | [-0.246, -0.127] | 0.0005 | works (5/5 seeds better) |
| 3 | graph/original ensemble | ridge | 2.656 | 2.877 | -0.221 | [-0.288, -0.159] | 0.0005 | works (5/5 seeds better) |
| 6 | graph/original ensemble | ridge | 3.111 | 3.343 | -0.232 | [-0.316, -0.150] | 0.0005 | works (5/5 seeds better) |
| 12 | graph/original ensemble | ridge | 3.506 | 3.690 | -0.184 | [-0.272, -0.098] | 0.0005 | works (5/5 seeds better) |
| 24 | graph/original ensemble | ridge | 3.782 | 3.885 | -0.102 | [-0.165, -0.042] | 0.0005 | works (5/5 seeds better) |

## rq1_graph

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | graph/original | graph/self_loops | 2.097 | 2.081 | +0.015 | [+0.003, +0.030] | 0.1500 | inconclusive |
| 1 | graph/original | graph/rewired | 2.097 | 2.096 | +0.000 | [-0.002, +0.002] | 1.0000 | inconclusive |
| 3 | graph/original | graph/self_loops | 2.656 | 2.675 | -0.019 | [-0.061, +0.016] | 1.0000 | inconclusive |
| 3 | graph/original | graph/rewired | 2.656 | 2.657 | -0.001 | [-0.005, +0.002] | 1.0000 | inconclusive |
| 6 | graph/original | graph/self_loops | 3.111 | 3.172 | -0.061 | [-0.124, -0.010] | 0.4536 | inconclusive |
| 6 | graph/original | graph/rewired | 3.111 | 3.112 | -0.001 | [-0.012, +0.008] | 1.0000 | inconclusive |
| 12 | graph/original | graph/self_loops | 3.506 | 3.553 | -0.046 | [-0.119, +0.012] | 1.0000 | inconclusive |
| 12 | graph/original | graph/rewired | 3.506 | 3.514 | -0.008 | [-0.019, +0.004] | 1.0000 | inconclusive |
| 24 | graph/original | graph/self_loops | 3.782 | 3.821 | -0.038 | [-0.123, +0.047] | 1.0000 | inconclusive |
| 24 | graph/original | graph/rewired | 3.782 | 3.789 | -0.006 | [-0.016, +0.002] | 1.0000 | inconclusive |

## rq2_lag

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | lag/lag24 | graph/original | 2.091 | 2.097 | -0.006 | [-0.011, +0.000] | 0.3012 | inconclusive |
| 3 | lag/lag24 | graph/original | 2.658 | 2.656 | +0.002 | [-0.011, +0.015] | 1.0000 | inconclusive |
| 6 | lag/lag24 | graph/original | 3.122 | 3.111 | +0.011 | [-0.011, +0.034] | 1.0000 | inconclusive |
| 12 | lag/lag24 | graph/original | 3.498 | 3.506 | -0.008 | [-0.028, +0.009] | 1.0000 | inconclusive |
| 24 | lag/lag24 | graph/original | 3.781 | 3.782 | -0.001 | [-0.016, +0.013] | 1.0000 | inconclusive |
| 6 | lag/lag24 | cross/lag24_self_loops | 3.122 | 3.142 | -0.020 | [-0.067, +0.021] | 1.0000 | inconclusive |
| 6 | lag/lag24 | cross/lag24_rewired | 3.122 | 3.108 | +0.014 | [+0.005, +0.025] | 0.1008 | inconclusive |

## rq3_penalty

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_constant_north_lambda0.06 | 3.109 | 3.129 | -0.020 | [-0.039, -0.004] | 0.0972 | inconclusive |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_full_shuffle_lambda0.06 | 3.109 | 3.119 | -0.010 | [-0.022, -0.000] | 0.6369 | inconclusive |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_laplacian_lambda0.06 | 3.109 | 3.118 | -0.009 | [-0.029, +0.006] | 1.0000 | inconclusive |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_reverse_wind_lambda0.06 | 3.109 | 3.119 | -0.010 | [-0.030, +0.006] | 1.0000 | inconclusive |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_within_month_shuffle_lambda0.06 | 3.109 | 3.117 | -0.008 | [-0.023, +0.003] | 1.0000 | inconclusive |
| 6 | fairness/original_actual_wind_lambda0.06 | graph/original | 3.109 | 3.111 | -0.002 | [-0.010, +0.007] | 1.0000 | inconclusive |
