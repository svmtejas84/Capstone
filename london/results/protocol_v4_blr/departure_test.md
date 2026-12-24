# Bengaluru: departure-from-normal model, test (post-hoc: 2026 was already scored once)

MAE (µg/m³), 5-seed ensembles, 42901 common pairs at 24 h. Settings chosen on validation: {"1": {"dim": 32, "lr": 0.001, "validation_mae": 7.548188987821863}, "12": {"dim": 32, "lr": 0.001, "validation_mae": 10.930361018208725}, "24": {"dim": 32, "lr": 0.0003, "validation_mae": 10.650070376570635}, "3": {"dim": 32, "lr": 0.001, "validation_mae": 9.382263457626735}, "6": {"dim": 32, "lr": 0.001, "validation_mae": 9.98556932993987}}.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| departure model (full) | 6.357 | 7.792 | 8.758 | 9.816 | 9.674 |
| departure model, no graph | 6.370 | 7.804 | 8.774 | 9.824 | 9.672 |
| departure model, shuffled wind | 6.362 | 7.789 | 8.759 | 9.813 | 9.669 |
| LightGBM + departure features | 6.054 | 7.178 | 7.852 | 8.463 | 9.281 |
| ST-PIGNN v2 | 8.311 | 9.282 | 10.696 | 11.480 | 11.995 |
| hybrid ST-PIGNN v2 (on LightGBM) | 6.175 | 7.454 | 8.210 | 8.887 | 9.552 |
| LightGBM | 6.174 | 7.454 | 8.215 | 8.890 | 9.568 |
| ST-PIGNN v1 + daily lag | 6.653 | 8.235 | 9.193 | 9.752 | 9.491 |
| attention | 7.321 | 9.097 | 10.792 | 10.944 | 12.105 |
| DCRNN | 7.063 | 9.286 | 10.234 | 10.979 | 10.145 |
| Graph WaveNet | 6.967 | 9.298 | 10.264 | 11.510 | 11.611 |
| LightGBM + attention blend | 6.174 | 7.454 | 8.215 | 8.890 | 9.652 |
| ridge | 7.127 | 9.011 | 10.028 | 10.131 | 9.564 |

## departure model vs departure model, no graph

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.013 | [-0.022, -0.005] | 0.052 | 1/5 | inconclusive |
| 3 h | -0.012 | [-0.021, -0.005] | 0.006 | 0/5 | inconclusive |
| 6 h | -0.016 | [-0.039, +0.006] | 0.368 | 0/5 | inconclusive |
| 12 h | -0.008 | [-0.021, +0.005] | 0.368 | 1/5 | inconclusive |
| 24 h | +0.002 | [-0.000, +0.003] | 0.202 | 1/5 | inconclusive |

## departure model vs departure model, shuffled wind

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.005 | [-0.013, +0.003] | 0.963 | 0/5 | inconclusive |
| 3 h | +0.003 | [-0.001, +0.006] | 0.758 | 0/5 | inconclusive |
| 6 h | -0.001 | [-0.011, +0.006] | 1.000 | 0/5 | inconclusive |
| 12 h | +0.003 | [-0.012, +0.018] | 1.000 | 1/5 | inconclusive |
| 24 h | +0.004 | [+0.001, +0.008] | 0.070 | 1/5 | inconclusive |

## departure model vs LightGBM + departure features

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.303 | [+0.171, +0.405] | 0.000 | 0/5 | B better |
| 3 h | +0.614 | [+0.417, +0.769] | 0.000 | 0/5 | B better |
| 6 h | +0.906 | [+0.605, +1.158] | 0.000 | 0/5 | B better |
| 12 h | +1.353 | [+0.915, +1.835] | 0.000 | 0/5 | B better |
| 24 h | +0.392 | [+0.193, +0.611] | 0.000 | 0/5 | B better |

## departure model vs LightGBM

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.184 | [+0.057, +0.278] | 0.005 | 0/5 | B better |
| 3 h | +0.338 | [+0.165, +0.455] | 0.001 | 0/5 | B better |
| 6 h | +0.543 | [+0.243, +0.780] | 0.000 | 0/5 | B better |
| 12 h | +0.926 | [+0.505, +1.363] | 0.000 | 0/5 | B better |
| 24 h | +0.106 | [-0.098, +0.332] | 0.363 | 0/5 | inconclusive |

## departure model vs LightGBM + attention blend

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.184 | [+0.057, +0.278] | 0.005 | 0/5 | B better |
| 3 h | +0.338 | [+0.165, +0.455] | 0.001 | 0/5 | B better |
| 6 h | +0.543 | [+0.243, +0.780] | 0.000 | 0/5 | B better |
| 12 h | +0.926 | [+0.505, +1.363] | 0.000 | 0/5 | B better |
| 24 h | +0.022 | [-0.184, +0.248] | 0.850 | 1/5 | inconclusive |

## departure model vs ST-PIGNN v2

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -1.954 | [-2.195, -1.692] | 0.000 | 5/5 | A better |
| 3 h | -1.491 | [-1.702, -1.270] | 0.000 | 5/5 | A better |
| 6 h | -1.938 | [-2.347, -1.527] | 0.000 | 5/5 | A better |
| 12 h | -1.664 | [-2.130, -1.145] | 0.000 | 5/5 | A better |
| 24 h | -2.321 | [-2.744, -1.869] | 0.000 | 5/5 | A better |

## departure model vs hybrid ST-PIGNN v2 (on LightGBM)

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.182 | [+0.056, +0.277] | 0.006 | 0/5 | B better |
| 3 h | +0.338 | [+0.169, +0.455] | 0.001 | 0/5 | B better |
| 6 h | +0.548 | [+0.247, +0.785] | 0.000 | 0/5 | B better |
| 12 h | +0.929 | [+0.509, +1.358] | 0.000 | 0/5 | B better |
| 24 h | +0.122 | [-0.078, +0.349] | 0.272 | 0/5 | inconclusive |

## departure model vs ST-PIGNN v1 + daily lag

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.296 | [-0.400, -0.189] | 0.000 | 5/5 | A better |
| 3 h | -0.444 | [-0.615, -0.293] | 0.000 | 5/5 | A better |
| 6 h | -0.435 | [-0.786, -0.162] | 0.035 | 5/5 | A better |
| 12 h | +0.064 | [-0.331, +0.413] | 0.766 | 1/5 | inconclusive |
| 24 h | +0.183 | [-0.107, +0.554] | 0.623 | 0/5 | inconclusive |

## departure model vs attention

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.963 | [-1.104, -0.804] | 0.000 | 5/5 | A better |
| 3 h | -1.305 | [-1.459, -1.120] | 0.000 | 5/5 | A better |
| 6 h | -2.034 | [-2.371, -1.730] | 0.000 | 5/5 | A better |
| 12 h | -1.128 | [-1.551, -0.594] | 0.000 | 5/5 | A better |
| 24 h | -2.431 | [-3.058, -1.892] | 0.000 | 5/5 | A better |

## departure model vs DCRNN

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.705 | [-0.851, -0.549] | 0.000 | 5/5 | A better |
| 3 h | -1.495 | [-1.683, -1.262] | 0.000 | 5/5 | A better |
| 6 h | -1.476 | [-1.844, -1.043] | 0.000 | 5/5 | A better |
| 12 h | -1.163 | [-1.619, -0.564] | 0.000 | 5/5 | A better |
| 24 h | -0.471 | [-0.708, -0.240] | 0.000 | 5/5 | A better |

## departure model vs Graph WaveNet

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.609 | [-0.753, -0.456] | 0.000 | 5/5 | A better |
| 3 h | -1.507 | [-1.875, -1.125] | 0.000 | 5/5 | A better |
| 6 h | -1.506 | [-1.985, -1.029] | 0.000 | 5/5 | A better |
| 12 h | -1.694 | [-2.324, -0.956] | 0.000 | 5/5 | A better |
| 24 h | -1.937 | [-2.543, -1.330] | 0.000 | 5/5 | A better |

## departure model vs ridge

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.770 | [-0.963, -0.533] | 0.000 | 5/5 | A better |
| 3 h | -1.219 | [-1.497, -0.856] | 0.000 | 5/5 | A better |
| 6 h | -1.270 | [-1.752, -0.724] | 0.000 | 5/5 | A better |
| 12 h | -0.315 | [-0.800, +0.296] | 0.547 | 5/5 | inconclusive |
| 24 h | +0.110 | [-0.330, +0.681] | 0.668 | 0/5 | inconclusive |
