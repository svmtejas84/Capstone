# London protocol v3 comparisons (2025 test, scored once)

Differences are A minus B in MAE (µg/m³) on identical pairs, 5-seed ensembles; negative means A is better. 95% CI from 7-day block bootstrap; p from 7-day sign-flip test, Holm-adjusted within each family.

## blend_vs_v1 (primary)

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | blend (LightGBM + attention) | v1 GINEConv-GRU | 2.136 | 2.343 | -0.207 | [-0.268, -0.162] | 0.0005 | A better |
| 3 | blend (LightGBM + attention) | v1 GINEConv-GRU | 2.794 | 2.942 | -0.148 | [-0.182, -0.121] | 0.0005 | A better |
| 6 | blend (LightGBM + attention) | v1 GINEConv-GRU | 3.322 | 3.489 | -0.167 | [-0.213, -0.119] | 0.0005 | A better |
| 12 | blend (LightGBM + attention) | v1 GINEConv-GRU | 3.848 | 3.975 | -0.127 | [-0.185, -0.075] | 0.0005 | A better |
| 24 | blend (LightGBM + attention) | v1 GINEConv-GRU | 4.354 | 4.502 | -0.148 | [-0.200, -0.105] | 0.0005 | A better |

## lgbm_vs_v1

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | v1 GINEConv-GRU | 2.225 | 2.343 | -0.117 | [-0.150, -0.083] | 0.0005 | A better |
| 3 | LightGBM | v1 GINEConv-GRU | 2.795 | 2.942 | -0.148 | [-0.192, -0.108] | 0.0005 | A better |
| 6 | LightGBM | v1 GINEConv-GRU | 3.339 | 3.489 | -0.150 | [-0.213, -0.077] | 0.0005 | A better |
| 12 | LightGBM | v1 GINEConv-GRU | 3.877 | 3.975 | -0.099 | [-0.178, -0.033] | 0.0094 | A better |
| 24 | LightGBM | v1 GINEConv-GRU | 4.351 | 4.502 | -0.151 | [-0.237, -0.088] | 0.0008 | A better |

## attn_vs_v1

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | v1 GINEConv-GRU | 2.141 | 2.343 | -0.201 | [-0.264, -0.155] | 0.0005 | A better |
| 3 | attention | v1 GINEConv-GRU | 2.859 | 2.942 | -0.084 | [-0.125, -0.046] | 0.0016 | A better |
| 6 | attention | v1 GINEConv-GRU | 3.430 | 3.489 | -0.059 | [-0.109, -0.008] | 0.0816 | inconclusive |
| 12 | attention | v1 GINEConv-GRU | 3.921 | 3.975 | -0.055 | [-0.111, +0.006] | 0.0816 | inconclusive |
| 24 | attention | v1 GINEConv-GRU | 4.452 | 4.502 | -0.049 | [-0.092, -0.003] | 0.0459 | A better |

## attn_vs_attn_self

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | attention, self only | 2.141 | 2.289 | -0.148 | [-0.193, -0.111] | 0.0005 | A better |
| 3 | attention | attention, self only | 2.859 | 2.865 | -0.006 | [-0.042, +0.037] | 1.0000 | inconclusive |
| 6 | attention | attention, self only | 3.430 | 3.439 | -0.009 | [-0.037, +0.020] | 1.0000 | inconclusive |
| 12 | attention | attention, self only | 3.921 | 3.936 | -0.016 | [-0.055, +0.021] | 1.0000 | inconclusive |
| 24 | attention | attention, self only | 4.452 | 4.472 | -0.020 | [-0.088, +0.043] | 1.0000 | inconclusive |

## lgbm_vs_attn

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | attention | 2.225 | 2.141 | +0.084 | [+0.039, +0.142] | 0.0005 | B better |
| 3 | LightGBM | attention | 2.795 | 2.859 | -0.064 | [-0.122, -0.010] | 0.0522 | inconclusive |
| 6 | LightGBM | attention | 3.339 | 3.430 | -0.091 | [-0.168, -0.015] | 0.0426 | A better |
| 12 | LightGBM | attention | 3.877 | 3.921 | -0.044 | [-0.109, +0.015] | 0.1760 | inconclusive |
| 24 | LightGBM | attention | 4.351 | 4.452 | -0.102 | [-0.191, -0.030] | 0.0424 | A better |

## blend_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | blend (LightGBM + attention) | ridge | 2.136 | 3.169 | -1.033 | [-1.551, -0.664] | 0.0005 | A better (5/5 seeds better) |
| 3 | blend (LightGBM + attention) | ridge | 2.794 | 3.453 | -0.659 | [-0.885, -0.488] | 0.0005 | A better (5/5 seeds better) |
| 6 | blend (LightGBM + attention) | ridge | 3.322 | 3.988 | -0.666 | [-0.887, -0.501] | 0.0005 | A better (5/5 seeds better) |
| 12 | blend (LightGBM + attention) | ridge | 3.848 | 4.355 | -0.507 | [-0.672, -0.379] | 0.0005 | A better (5/5 seeds better) |
| 24 | blend (LightGBM + attention) | ridge | 4.354 | 4.558 | -0.204 | [-0.343, -0.089] | 0.0005 | A better (5/5 seeds better) |

## lgbm_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | ridge | 2.225 | 3.169 | -0.943 | [-1.445, -0.594] | 0.0005 | A better (5/5 seeds better) |
| 3 | LightGBM | ridge | 2.795 | 3.453 | -0.658 | [-0.900, -0.476] | 0.0005 | A better (5/5 seeds better) |
| 6 | LightGBM | ridge | 3.339 | 3.988 | -0.649 | [-0.882, -0.471] | 0.0005 | A better (5/5 seeds better) |
| 12 | LightGBM | ridge | 3.877 | 4.355 | -0.478 | [-0.660, -0.342] | 0.0005 | A better (5/5 seeds better) |
| 24 | LightGBM | ridge | 4.351 | 4.558 | -0.207 | [-0.352, -0.099] | 0.0005 | A better (5/5 seeds better) |

## attn_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | ridge | 2.141 | 3.169 | -1.027 | [-1.546, -0.658] | 0.0005 | A better (5/5 seeds better) |
| 3 | attention | ridge | 2.859 | 3.453 | -0.594 | [-0.805, -0.437] | 0.0005 | A better (5/5 seeds better) |
| 6 | attention | ridge | 3.430 | 3.988 | -0.558 | [-0.734, -0.421] | 0.0005 | A better (5/5 seeds better) |
| 12 | attention | ridge | 3.921 | 4.355 | -0.434 | [-0.581, -0.319] | 0.0005 | A better (5/5 seeds better) |
| 24 | attention | ridge | 4.452 | 4.558 | -0.105 | [-0.239, +0.020] | 0.1097 | inconclusive (4/5 seeds better) |

## v1_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | v1 GINEConv-GRU | ridge | 2.343 | 3.169 | -0.826 | [-1.315, -0.485] | 0.0005 | A better (5/5 seeds better) |
| 3 | v1 GINEConv-GRU | ridge | 2.942 | 3.453 | -0.510 | [-0.732, -0.339] | 0.0005 | A better (5/5 seeds better) |
| 6 | v1 GINEConv-GRU | ridge | 3.489 | 3.988 | -0.499 | [-0.721, -0.335] | 0.0005 | A better (5/5 seeds better) |
| 12 | v1 GINEConv-GRU | ridge | 3.975 | 4.355 | -0.380 | [-0.561, -0.239] | 0.0005 | A better (5/5 seeds better) |
| 24 | v1 GINEConv-GRU | ridge | 4.502 | 4.558 | -0.056 | [-0.187, +0.063] | 0.4058 | inconclusive (5/5 seeds better) |
