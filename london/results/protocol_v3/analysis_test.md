# London protocol v1 analysis (test)

Differences are A minus B in MAE (µg/m³); negative means A is better. 95% CI from 7-day block bootstrap; p from 7-day sign-flip test, Holm-adjusted within each family.

## verdict

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | graph/original ensemble | ridge | 2.343 | 3.169 | -0.826 | [-1.315, -0.485] | 0.0005 | works (5/5 seeds better) |
| 3 | graph/original ensemble | ridge | 2.942 | 3.453 | -0.510 | [-0.732, -0.339] | 0.0005 | works (5/5 seeds better) |
| 6 | graph/original ensemble | ridge | 3.489 | 3.988 | -0.499 | [-0.721, -0.335] | 0.0005 | works (5/5 seeds better) |
| 12 | graph/original ensemble | ridge | 3.975 | 4.355 | -0.380 | [-0.561, -0.239] | 0.0005 | works (5/5 seeds better) |
| 24 | graph/original ensemble | ridge | 4.502 | 4.558 | -0.056 | [-0.187, +0.063] | 0.4058 | inconclusive (5/5 seeds better) |

## rq1_graph

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | graph/original | graph/self_loops | 2.343 | 2.342 | +0.001 | [-0.013, +0.015] | 1.0000 | inconclusive |
| 1 | graph/original | graph/rewired | 2.343 | 2.344 | -0.002 | [-0.006, +0.003] | 1.0000 | inconclusive |
| 3 | graph/original | graph/self_loops | 2.942 | 2.947 | -0.005 | [-0.066, +0.042] | 1.0000 | inconclusive |
| 3 | graph/original | graph/rewired | 2.942 | 2.936 | +0.007 | [+0.002, +0.012] | 0.0504 | inconclusive |
| 6 | graph/original | graph/self_loops | 3.489 | 3.495 | -0.006 | [-0.072, +0.053] | 1.0000 | inconclusive |
| 6 | graph/original | graph/rewired | 3.489 | 3.477 | +0.012 | [+0.006, +0.017] | 0.0010 | B better |
| 12 | graph/original | graph/self_loops | 3.975 | 4.048 | -0.073 | [-0.157, +0.005] | 0.4744 | inconclusive |
| 12 | graph/original | graph/rewired | 3.975 | 3.982 | -0.006 | [-0.020, +0.009] | 1.0000 | inconclusive |
| 24 | graph/original | graph/self_loops | 4.502 | 4.553 | -0.051 | [-0.141, +0.034] | 1.0000 | inconclusive |
| 24 | graph/original | graph/rewired | 4.502 | 4.501 | +0.000 | [-0.014, +0.016] | 1.0000 | inconclusive |

## rq2_lag

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | lag/lag24 | graph/original | 2.334 | 2.343 | -0.009 | [-0.028, +0.008] | 1.0000 | inconclusive |
| 3 | lag/lag24 | graph/original | 2.911 | 2.942 | -0.032 | [-0.050, -0.017] | 0.0007 | A better |
| 6 | lag/lag24 | graph/original | 3.445 | 3.489 | -0.044 | [-0.073, -0.020] | 0.0300 | A better |
| 12 | lag/lag24 | graph/original | 3.976 | 3.975 | +0.000 | [-0.018, +0.018] | 1.0000 | inconclusive |
| 24 | lag/lag24 | graph/original | 4.474 | 4.502 | -0.028 | [-0.053, -0.007] | 0.0300 | A better |
| 6 | lag/lag24 | cross/lag24_self_loops | 3.445 | 3.463 | -0.018 | [-0.103, +0.049] | 1.0000 | inconclusive |
| 6 | lag/lag24 | cross/lag24_rewired | 3.445 | 3.458 | -0.013 | [-0.025, -0.003] | 0.1044 | inconclusive |

## rq3_penalty

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_constant_north_lambda0.06 | 3.472 | 3.493 | -0.021 | [-0.037, -0.008] | 0.0160 | A better |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_full_shuffle_lambda0.06 | 3.472 | 3.487 | -0.015 | [-0.031, -0.002] | 0.0825 | inconclusive |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_laplacian_lambda0.06 | 3.472 | 3.506 | -0.034 | [-0.067, -0.008] | 0.0825 | inconclusive |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_reverse_wind_lambda0.06 | 3.472 | 3.478 | -0.006 | [-0.016, +0.005] | 0.3093 | inconclusive |
| 6 | fairness/original_actual_wind_lambda0.06 | fairness/original_within_month_shuffle_lambda0.06 | 3.472 | 3.483 | -0.011 | [-0.019, -0.005] | 0.0060 | A better |
| 6 | fairness/original_actual_wind_lambda0.06 | graph/original | 3.472 | 3.489 | -0.017 | [-0.032, -0.002] | 0.0612 | inconclusive |
