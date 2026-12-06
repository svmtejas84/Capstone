# London protocol v1 analysis (validation)

Differences are A minus B in MAE (µg/m³); negative means A is better. 95% CI from 7-day block bootstrap; p from 7-day sign-flip test, Holm-adjusted within each family.

## verdict

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | graph/original ensemble | ridge | 2.128 | 2.402 | -0.274 | [-0.369, -0.205] | 0.0005 | works (5/5 seeds better) |
| 3 | graph/original ensemble | ridge | 2.683 | 2.960 | -0.277 | [-0.362, -0.205] | 0.0005 | works (5/5 seeds better) |
| 6 | graph/original ensemble | ridge | 3.117 | 3.406 | -0.289 | [-0.382, -0.205] | 0.0005 | works (5/5 seeds better) |
| 12 | graph/original ensemble | ridge | 3.478 | 3.736 | -0.258 | [-0.371, -0.163] | 0.0005 | works (5/5 seeds better) |
| 24 | graph/original ensemble | ridge | 3.768 | 3.919 | -0.151 | [-0.251, -0.068] | 0.0005 | works (5/5 seeds better) |

## rq1_graph

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | graph/original | graph/self_loops | 2.128 | 2.124 | +0.004 | [-0.009, +0.015] | 1.0000 | inconclusive |
| 1 | graph/original | graph/rewired | 2.128 | 2.131 | -0.004 | [-0.008, -0.000] | 0.8405 | inconclusive |
| 3 | graph/original | graph/self_loops | 2.683 | 2.693 | -0.010 | [-0.050, +0.023] | 1.0000 | inconclusive |
| 3 | graph/original | graph/rewired | 2.683 | 2.684 | -0.001 | [-0.005, +0.002] | 1.0000 | inconclusive |
| 6 | graph/original | graph/self_loops | 3.117 | 3.170 | -0.053 | [-0.109, -0.009] | 0.3940 | inconclusive |
| 6 | graph/original | graph/rewired | 3.117 | 3.113 | +0.004 | [-0.002, +0.011] | 1.0000 | inconclusive |
| 12 | graph/original | graph/self_loops | 3.478 | 3.501 | -0.023 | [-0.096, +0.043] | 1.0000 | inconclusive |
| 12 | graph/original | graph/rewired | 3.478 | 3.485 | -0.007 | [-0.024, +0.007] | 1.0000 | inconclusive |
| 24 | graph/original | graph/self_loops | 3.768 | 3.754 | +0.014 | [-0.052, +0.080] | 1.0000 | inconclusive |
| 24 | graph/original | graph/rewired | 3.768 | 3.776 | -0.008 | [-0.018, +0.004] | 1.0000 | inconclusive |

## rq2_lag

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | lag/lag24 | graph/original | 2.127 | 2.128 | -0.001 | [-0.008, +0.005] | 0.8937 | inconclusive |
| 3 | lag/lag24 | graph/original | 2.668 | 2.683 | -0.015 | [-0.029, +0.001] | 0.3935 | inconclusive |
| 6 | lag/lag24 | graph/original | 3.098 | 3.117 | -0.019 | [-0.046, +0.006] | 0.7064 | inconclusive |
| 12 | lag/lag24 | graph/original | 3.466 | 3.478 | -0.013 | [-0.026, +0.001] | 0.3090 | inconclusive |
| 24 | lag/lag24 | graph/original | 3.774 | 3.768 | +0.006 | [-0.009, +0.019] | 0.8937 | inconclusive |
| 6 | lag/lag24 | cross/lag24_self_loops | 3.098 | 3.140 | -0.042 | [-0.093, +0.005] | 0.4732 | inconclusive |
| 6 | lag/lag24 | cross/lag24_rewired | 3.098 | 3.107 | -0.009 | [-0.015, -0.002] | 0.0973 | inconclusive |
