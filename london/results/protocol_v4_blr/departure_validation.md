# Bengaluru: departure-from-normal model, validation

MAE (µg/m³), 5-seed ensembles, 23817 common pairs at 24 h. Settings chosen on validation: {"1": {"dim": 32, "lr": 0.001, "validation_mae": 7.548188987821863}, "12": {"dim": 32, "lr": 0.001, "validation_mae": 10.930361018208725}, "24": {"dim": 32, "lr": 0.0003, "validation_mae": 10.650070376570635}, "3": {"dim": 32, "lr": 0.001, "validation_mae": 9.382263457626735}, "6": {"dim": 32, "lr": 0.001, "validation_mae": 9.98556932993987}}.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| departure model (full) | 7.516 | 9.097 | 9.866 | 10.658 | 10.585 |
| departure model, no graph | 7.519 | 9.105 | 9.877 | 10.658 | 10.584 |
| departure model, shuffled wind | 7.516 | 9.099 | 9.874 | 10.654 | 10.586 |
| LightGBM + departure features | 7.148 | 8.441 | 9.264 | 9.903 | 10.382 |
| ST-PIGNN v2 | 9.393 | 11.139 | 12.711 | 14.101 | 12.521 |
| hybrid ST-PIGNN v2 (on LightGBM) | 7.273 | 8.686 | 9.571 | 10.127 | 10.649 |
| LightGBM | 7.273 | 8.685 | 9.571 | 10.146 | 10.652 |
| ST-PIGNN v1 + daily lag | 7.948 | 9.520 | 10.332 | 10.774 | 11.059 |
| attention | 8.545 | 10.836 | 12.425 | 13.897 | 11.623 |
| DCRNN | 8.497 | 10.947 | 12.698 | 13.582 | 11.464 |
| Graph WaveNet | 8.216 | 10.994 | 12.940 | 14.584 | 12.656 |
| LightGBM + attention blend | 7.273 | 8.685 | 9.571 | 10.146 | 10.615 |
| ridge | 8.696 | 11.022 | 12.707 | 13.170 | 11.628 |

## departure model vs departure model, no graph

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.003 | [-0.019, +0.012] | 1.000 | 0/5 | inconclusive |
| 3 h | -0.008 | [-0.021, +0.004] | 1.000 | 0/5 | inconclusive |
| 6 h | -0.011 | [-0.036, +0.013] | 1.000 | 0/5 | inconclusive |
| 12 h | +0.000 | [-0.014, +0.014] | 1.000 | 0/5 | inconclusive |
| 24 h | +0.002 | [-0.001, +0.004] | 1.000 | 0/5 | inconclusive |

## departure model vs departure model, shuffled wind

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.000 | [-0.010, +0.009] | 1.000 | 0/5 | inconclusive |
| 3 h | -0.002 | [-0.008, +0.004] | 1.000 | 0/5 | inconclusive |
| 6 h | -0.008 | [-0.014, -0.000] | 0.183 | 0/5 | inconclusive |
| 12 h | +0.005 | [-0.008, +0.019] | 1.000 | 0/5 | inconclusive |
| 24 h | -0.001 | [-0.007, +0.005] | 1.000 | 0/5 | inconclusive |

## departure model vs LightGBM + departure features

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.368 | [+0.279, +0.459] | 0.000 | 0/5 | B better |
| 3 h | +0.656 | [+0.476, +0.834] | 0.000 | 0/5 | B better |
| 6 h | +0.602 | [+0.377, +0.842] | 0.000 | 0/5 | B better |
| 12 h | +0.755 | [+0.500, +1.008] | 0.000 | 0/5 | B better |
| 24 h | +0.204 | [+0.005, +0.382] | 0.058 | 0/5 | inconclusive |

## departure model vs LightGBM

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.242 | [+0.161, +0.322] | 0.000 | 0/5 | B better |
| 3 h | +0.412 | [+0.244, +0.571] | 0.000 | 0/5 | B better |
| 6 h | +0.295 | [+0.034, +0.526] | 0.047 | 0/5 | B better |
| 12 h | +0.513 | [+0.249, +0.760] | 0.001 | 0/5 | B better |
| 24 h | -0.067 | [-0.283, +0.114] | 0.505 | 3/5 | inconclusive |

## departure model vs LightGBM + attention blend

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.242 | [+0.161, +0.322] | 0.000 | 0/5 | B better |
| 3 h | +0.412 | [+0.244, +0.571] | 0.000 | 0/5 | B better |
| 6 h | +0.295 | [+0.034, +0.526] | 0.047 | 0/5 | B better |
| 12 h | +0.513 | [+0.249, +0.760] | 0.001 | 0/5 | B better |
| 24 h | -0.030 | [-0.221, +0.134] | 0.740 | 2/5 | inconclusive |

## departure model vs ST-PIGNN v2

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -1.877 | [-2.297, -1.404] | 0.000 | 5/5 | A better |
| 3 h | -2.042 | [-2.628, -1.608] | 0.000 | 5/5 | A better |
| 6 h | -2.845 | [-3.506, -2.185] | 0.000 | 5/5 | A better |
| 12 h | -3.443 | [-4.327, -2.554] | 0.000 | 5/5 | A better |
| 24 h | -1.936 | [-2.454, -1.371] | 0.000 | 5/5 | A better |

## departure model vs hybrid ST-PIGNN v2 (on LightGBM)

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.243 | [+0.163, +0.325] | 0.000 | 0/5 | B better |
| 3 h | +0.411 | [+0.248, +0.565] | 0.000 | 0/5 | B better |
| 6 h | +0.294 | [+0.035, +0.525] | 0.043 | 0/5 | B better |
| 12 h | +0.532 | [+0.276, +0.776] | 0.001 | 0/5 | B better |
| 24 h | -0.064 | [-0.262, +0.108] | 0.502 | 2/5 | inconclusive |

## departure model vs ST-PIGNN v1 + daily lag

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.432 | [-0.544, -0.348] | 0.000 | 5/5 | A better |
| 3 h | -0.424 | [-0.590, -0.293] | 0.000 | 5/5 | A better |
| 6 h | -0.466 | [-0.685, -0.275] | 0.001 | 5/5 | A better |
| 12 h | -0.116 | [-0.343, +0.104] | 0.356 | 2/5 | inconclusive |
| 24 h | -0.473 | [-0.692, -0.283] | 0.001 | 5/5 | A better |

## departure model vs attention

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -1.029 | [-1.325, -0.788] | 0.000 | 5/5 | A better |
| 3 h | -1.739 | [-2.167, -1.392] | 0.000 | 5/5 | A better |
| 6 h | -2.559 | [-3.098, -2.078] | 0.000 | 5/5 | A better |
| 12 h | -3.239 | [-4.093, -2.491] | 0.000 | 5/5 | A better |
| 24 h | -1.038 | [-1.475, -0.643] | 0.000 | 5/5 | A better |

## departure model vs DCRNN

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.982 | [-1.252, -0.742] | 0.000 | 5/5 | A better |
| 3 h | -1.850 | [-2.251, -1.497] | 0.000 | 5/5 | A better |
| 6 h | -2.833 | [-3.482, -2.231] | 0.000 | 5/5 | A better |
| 12 h | -2.924 | [-3.672, -2.251] | 0.000 | 5/5 | A better |
| 24 h | -0.879 | [-1.184, -0.559] | 0.000 | 5/5 | A better |

## departure model vs Graph WaveNet

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.701 | [-0.886, -0.530] | 0.000 | 5/5 | A better |
| 3 h | -1.898 | [-2.382, -1.477] | 0.000 | 5/5 | A better |
| 6 h | -3.075 | [-3.787, -2.488] | 0.000 | 5/5 | A better |
| 12 h | -3.926 | [-4.970, -2.939] | 0.000 | 5/5 | A better |
| 24 h | -2.071 | [-2.844, -1.278] | 0.000 | 5/5 | A better |

## departure model vs ridge

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -1.180 | [-1.379, -1.008] | 0.000 | 5/5 | A better |
| 3 h | -1.926 | [-2.245, -1.653] | 0.000 | 5/5 | A better |
| 6 h | -2.841 | [-3.402, -2.326] | 0.000 | 5/5 | A better |
| 12 h | -2.512 | [-3.082, -1.970] | 0.000 | 5/5 | A better |
| 24 h | -1.043 | [-1.311, -0.808] | 0.000 | 5/5 | A better |
