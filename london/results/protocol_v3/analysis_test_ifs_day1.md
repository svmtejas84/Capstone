# London protocol v3 analysis (test_ifs_day1)

Differences are A minus B in MAE (µg/m³); negative means A is better. 95% CI from 7-day block bootstrap; p from 7-day sign-flip test, Holm-adjusted within each family.

## verdict

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | graph/original ensemble | ridge | 2.354 | 3.165 | -0.811 | [-1.296, -0.467] | 0.0005 | works (5/5 seeds better) |
| 3 | graph/original ensemble | ridge | 2.958 | 3.452 | -0.494 | [-0.706, -0.335] | 0.0005 | works (5/5 seeds better) |
| 6 | graph/original ensemble | ridge | 3.528 | 3.995 | -0.467 | [-0.677, -0.310] | 0.0005 | works (5/5 seeds better) |
| 12 | graph/original ensemble | ridge | 4.014 | 4.368 | -0.354 | [-0.544, -0.214] | 0.0005 | works (5/5 seeds better) |
| 24 | graph/original ensemble | ridge | 4.513 | 4.552 | -0.038 | [-0.173, +0.091] | 0.5861 | inconclusive (5/5 seeds better) |

## rq1_graph

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | graph/original | graph/self_loops | 2.354 | 2.348 | +0.006 | [-0.012, +0.035] | 1.0000 | inconclusive |
| 1 | graph/original | graph/rewired | 2.354 | 2.356 | -0.001 | [-0.007, +0.004] | 1.0000 | inconclusive |
| 3 | graph/original | graph/self_loops | 2.958 | 2.953 | +0.005 | [-0.030, +0.041] | 1.0000 | inconclusive |
| 3 | graph/original | graph/rewired | 2.958 | 2.950 | +0.009 | [+0.004, +0.015] | 0.0010 | B better |
| 6 | graph/original | graph/self_loops | 3.528 | 3.536 | -0.008 | [-0.066, +0.052] | 1.0000 | inconclusive |
| 6 | graph/original | graph/rewired | 3.528 | 3.515 | +0.013 | [+0.008, +0.020] | 0.0010 | B better |
| 12 | graph/original | graph/self_loops | 4.014 | 4.111 | -0.097 | [-0.171, -0.025] | 0.0208 | A better |
| 12 | graph/original | graph/rewired | 4.014 | 4.015 | -0.001 | [-0.017, +0.013] | 1.0000 | inconclusive |
| 24 | graph/original | graph/self_loops | 4.513 | 4.558 | -0.045 | [-0.123, +0.038] | 1.0000 | inconclusive |
| 24 | graph/original | graph/rewired | 4.513 | 4.506 | +0.007 | [-0.005, +0.022] | 1.0000 | inconclusive |

## rq2_lag

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | lag/lag24 | graph/original | 2.342 | 2.354 | -0.012 | [-0.035, +0.005] | 1.0000 | inconclusive |
| 3 | lag/lag24 | graph/original | 2.921 | 2.958 | -0.037 | [-0.059, -0.021] | 0.0014 | A better |
| 6 | lag/lag24 | graph/original | 3.466 | 3.528 | -0.062 | [-0.101, -0.033] | 0.0066 | A better |
| 12 | lag/lag24 | graph/original | 4.013 | 4.014 | -0.001 | [-0.018, +0.016] | 1.0000 | inconclusive |
| 24 | lag/lag24 | graph/original | 4.476 | 4.513 | -0.037 | [-0.064, -0.015] | 0.0066 | A better |
| 6 | lag/lag24 | cross/lag24_self_loops | 3.466 | 3.492 | -0.026 | [-0.093, +0.030] | 1.0000 | inconclusive |
| 6 | lag/lag24 | cross/lag24_rewired | 3.466 | 3.483 | -0.017 | [-0.029, -0.007] | 0.0176 | A better |

## rq3_penalty

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_constant_north_lambda0.06 | 3.512 | 3.530 | -0.018 | [-0.033, -0.006] | 0.0400 | A better |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_full_shuffle_lambda0.06 | 3.512 | 3.519 | -0.007 | [-0.022, +0.007] | 0.6635 | inconclusive |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_laplacian_lambda0.06 | 3.512 | 3.539 | -0.027 | [-0.059, -0.003] | 0.2001 | inconclusive |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_reverse_wind_lambda0.06 | 3.512 | 3.509 | +0.004 | [-0.006, +0.013] | 0.6635 | inconclusive |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_within_month_shuffle_lambda0.06 | 3.512 | 3.522 | -0.010 | [-0.017, -0.004] | 0.0066 | A better |
| 6 | fairness/original_actual_wind_lambda0.06 | graph/original | 3.512 | 3.528 | -0.016 | [-0.031, -0.003] | 0.0864 | inconclusive |
