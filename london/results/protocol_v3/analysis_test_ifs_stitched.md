# London protocol v3 analysis (test_ifs_stitched)

Differences are A minus B in MAE (µg/m³); negative means A is better. 95% CI from 7-day block bootstrap; p from 7-day sign-flip test, Holm-adjusted within each family.

## verdict

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | graph/original ensemble | ridge | 2.348 | 3.179 | -0.831 | [-1.329, -0.485] | 0.0005 | works (5/5 seeds better) |
| 3 | graph/original ensemble | ridge | 2.959 | 3.462 | -0.502 | [-0.718, -0.337] | 0.0005 | works (5/5 seeds better) |
| 6 | graph/original ensemble | ridge | 3.536 | 3.997 | -0.462 | [-0.674, -0.303] | 0.0005 | works (5/5 seeds better) |
| 12 | graph/original ensemble | ridge | 4.015 | 4.369 | -0.354 | [-0.546, -0.216] | 0.0005 | works (5/5 seeds better) |
| 24 | graph/original ensemble | ridge | 4.506 | 4.559 | -0.053 | [-0.187, +0.069] | 0.4398 | inconclusive (5/5 seeds better) |

## rq1_graph

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | graph/original | graph/self_loops | 2.348 | 2.346 | +0.002 | [-0.012, +0.022] | 1.0000 | inconclusive |
| 1 | graph/original | graph/rewired | 2.348 | 2.350 | -0.002 | [-0.007, +0.002] | 1.0000 | inconclusive |
| 3 | graph/original | graph/self_loops | 2.959 | 2.962 | -0.003 | [-0.050, +0.036] | 1.0000 | inconclusive |
| 3 | graph/original | graph/rewired | 2.959 | 2.950 | +0.009 | [+0.004, +0.015] | 0.0010 | B better |
| 6 | graph/original | graph/self_loops | 3.536 | 3.552 | -0.016 | [-0.067, +0.040] | 1.0000 | inconclusive |
| 6 | graph/original | graph/rewired | 3.536 | 3.522 | +0.013 | [+0.008, +0.020] | 0.0010 | B better |
| 12 | graph/original | graph/self_loops | 4.015 | 4.100 | -0.085 | [-0.162, -0.001] | 0.1688 | inconclusive |
| 12 | graph/original | graph/rewired | 4.015 | 4.018 | -0.003 | [-0.018, +0.011] | 1.0000 | inconclusive |
| 24 | graph/original | graph/self_loops | 4.506 | 4.539 | -0.033 | [-0.109, +0.053] | 1.0000 | inconclusive |
| 24 | graph/original | graph/rewired | 4.506 | 4.503 | +0.004 | [-0.010, +0.019] | 1.0000 | inconclusive |

## rq2_lag

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | lag/lag24 | graph/original | 2.341 | 2.348 | -0.007 | [-0.024, +0.007] | 1.0000 | inconclusive |
| 3 | lag/lag24 | graph/original | 2.926 | 2.959 | -0.033 | [-0.054, -0.018] | 0.0007 | A better |
| 6 | lag/lag24 | graph/original | 3.481 | 3.536 | -0.055 | [-0.087, -0.029] | 0.0066 | A better |
| 12 | lag/lag24 | graph/original | 4.015 | 4.015 | -0.000 | [-0.018, +0.017] | 1.0000 | inconclusive |
| 24 | lag/lag24 | graph/original | 4.473 | 4.506 | -0.033 | [-0.058, -0.013] | 0.0075 | A better |
| 6 | lag/lag24 | cross/lag24_self_loops | 3.481 | 3.510 | -0.029 | [-0.098, +0.030] | 1.0000 | inconclusive |
| 6 | lag/lag24 | cross/lag24_rewired | 3.481 | 3.497 | -0.017 | [-0.029, -0.008] | 0.0075 | A better |

## rq3_penalty

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_constant_north_lambda0.06 | 3.518 | 3.537 | -0.019 | [-0.036, -0.008] | 0.0265 | A better |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_full_shuffle_lambda0.06 | 3.518 | 3.525 | -0.007 | [-0.022, +0.006] | 0.6277 | inconclusive |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_laplacian_lambda0.06 | 3.518 | 3.546 | -0.028 | [-0.059, -0.003] | 0.1908 | inconclusive |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_reverse_wind_lambda0.06 | 3.518 | 3.518 | -0.000 | [-0.011, +0.010] | 0.9398 | inconclusive |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_within_month_shuffle_lambda0.06 | 3.518 | 3.528 | -0.011 | [-0.018, -0.005] | 0.0054 | A better |
| 6 | fairness/original_actual_wind_lambda0.06 | graph/original | 3.518 | 3.536 | -0.018 | [-0.033, -0.004] | 0.0372 | A better |
