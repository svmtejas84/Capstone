# London protocol v1 analysis (validation)

Differences are A minus B in MAE (µg/m³); negative means A is better. 95% CI from 7-day block bootstrap; p from 7-day sign-flip test, Holm-adjusted within each family.

## verdict

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | graph/original ensemble | ridge | 2.048 | 2.266 | -0.218 | [-0.304, -0.150] | 0.0005 | works (5/5 seeds better) |
| 3 | graph/original ensemble | ridge | 2.617 | 2.917 | -0.300 | [-0.424, -0.204] | 0.0005 | works (5/5 seeds better) |
| 6 | graph/original ensemble | ridge | 3.081 | 3.402 | -0.321 | [-0.461, -0.207] | 0.0005 | works (5/5 seeds better) |
| 12 | graph/original ensemble | ridge | 3.414 | 3.699 | -0.284 | [-0.428, -0.167] | 0.0005 | works (5/5 seeds better) |
| 24 | graph/original ensemble | ridge | 3.670 | 3.789 | -0.119 | [-0.205, -0.047] | 0.0007 | works (5/5 seeds better) |

## rq1_graph

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | graph/original | graph/self_loops | 2.048 | 2.036 | +0.012 | [-0.002, +0.026] | 0.6299 | inconclusive |
| 1 | graph/original | graph/rewired | 2.048 | 2.048 | +0.000 | [-0.001, +0.003] | 1.0000 | inconclusive |
| 3 | graph/original | graph/self_loops | 2.617 | 2.614 | +0.002 | [-0.026, +0.032] | 1.0000 | inconclusive |
| 3 | graph/original | graph/rewired | 2.617 | 2.618 | -0.001 | [-0.005, +0.002] | 1.0000 | inconclusive |
| 6 | graph/original | graph/self_loops | 3.081 | 3.097 | -0.016 | [-0.072, +0.038] | 1.0000 | inconclusive |
| 6 | graph/original | graph/rewired | 3.081 | 3.080 | +0.001 | [-0.009, +0.010] | 1.0000 | inconclusive |
| 12 | graph/original | graph/self_loops | 3.414 | 3.487 | -0.072 | [-0.135, +0.001] | 0.6299 | inconclusive |
| 12 | graph/original | graph/rewired | 3.414 | 3.416 | -0.002 | [-0.014, +0.009] | 1.0000 | inconclusive |
| 24 | graph/original | graph/self_loops | 3.670 | 3.721 | -0.051 | [-0.138, +0.040] | 1.0000 | inconclusive |
| 24 | graph/original | graph/rewired | 3.670 | 3.667 | +0.003 | [-0.004, +0.009] | 1.0000 | inconclusive |

## rq2_lag

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | lag/lag24 | graph/original | 2.038 | 2.048 | -0.010 | [-0.018, -0.003] | 0.0612 | inconclusive |
| 3 | lag/lag24 | graph/original | 2.599 | 2.617 | -0.017 | [-0.033, -0.004] | 0.0865 | inconclusive |
| 6 | lag/lag24 | graph/original | 3.053 | 3.081 | -0.028 | [-0.048, -0.010] | 0.0315 | A better |
| 12 | lag/lag24 | graph/original | 3.417 | 3.414 | +0.003 | [-0.016, +0.022] | 1.0000 | inconclusive |
| 24 | lag/lag24 | graph/original | 3.667 | 3.670 | -0.003 | [-0.019, +0.013] | 1.0000 | inconclusive |
| 6 | lag/lag24 | cross/lag24_self_loops | 3.053 | 3.060 | -0.007 | [-0.061, +0.047] | 1.0000 | inconclusive |
| 6 | lag/lag24 | cross/lag24_rewired | 3.053 | 3.049 | +0.004 | [-0.005, +0.013] | 1.0000 | inconclusive |
