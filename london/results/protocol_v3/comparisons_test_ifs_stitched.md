# London protocol v3 comparisons (2025, frozen models, weather inputs = latest IFS forecast run instead of ERA5)

Differences are A minus B in MAE (µg/m³) on identical pairs, 5-seed ensembles; negative means A is better. 95% CI from 7-day block bootstrap; p from 7-day sign-flip test, Holm-adjusted within each family.

## blend_vs_v1 (primary)

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | blend (LightGBM + attention) | v1 GINEConv-GRU | 2.142 | 2.348 | -0.207 | [-0.270, -0.161] | 0.0005 | A better |
| 3 | blend (LightGBM + attention) | v1 GINEConv-GRU | 2.803 | 2.959 | -0.156 | [-0.193, -0.124] | 0.0005 | A better |
| 6 | blend (LightGBM + attention) | v1 GINEConv-GRU | 3.351 | 3.536 | -0.185 | [-0.237, -0.135] | 0.0005 | A better |
| 12 | blend (LightGBM + attention) | v1 GINEConv-GRU | 3.876 | 4.015 | -0.139 | [-0.204, -0.083] | 0.0005 | A better |
| 24 | blend (LightGBM + attention) | v1 GINEConv-GRU | 4.351 | 4.506 | -0.155 | [-0.220, -0.103] | 0.0005 | A better |

## lgbm_vs_v1

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | v1 GINEConv-GRU | 2.226 | 2.348 | -0.122 | [-0.169, -0.083] | 0.0005 | A better |
| 3 | LightGBM | v1 GINEConv-GRU | 2.825 | 2.959 | -0.134 | [-0.194, -0.081] | 0.0005 | A better |
| 6 | LightGBM | v1 GINEConv-GRU | 3.377 | 3.536 | -0.158 | [-0.233, -0.086] | 0.0005 | A better |
| 12 | LightGBM | v1 GINEConv-GRU | 3.919 | 4.015 | -0.096 | [-0.191, -0.024] | 0.0318 | A better |
| 24 | LightGBM | v1 GINEConv-GRU | 4.344 | 4.506 | -0.163 | [-0.284, -0.078] | 0.0044 | A better |

## attn_vs_v1

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | v1 GINEConv-GRU | 2.147 | 2.348 | -0.201 | [-0.264, -0.155] | 0.0005 | A better |
| 3 | attention | v1 GINEConv-GRU | 2.869 | 2.959 | -0.091 | [-0.132, -0.052] | 0.0005 | A better |
| 6 | attention | v1 GINEConv-GRU | 3.468 | 3.536 | -0.067 | [-0.116, -0.015] | 0.0753 | inconclusive |
| 12 | attention | v1 GINEConv-GRU | 3.946 | 4.015 | -0.069 | [-0.125, -0.006] | 0.0753 | inconclusive |
| 24 | attention | v1 GINEConv-GRU | 4.461 | 4.506 | -0.045 | [-0.092, +0.002] | 0.0753 | inconclusive |

## attn_vs_attn_self

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | attention, self only | 2.147 | 2.297 | -0.149 | [-0.197, -0.111] | 0.0005 | A better |
| 3 | attention | attention, self only | 2.869 | 2.879 | -0.010 | [-0.045, +0.028] | 1.0000 | inconclusive |
| 6 | attention | attention, self only | 3.468 | 3.475 | -0.007 | [-0.032, +0.022] | 1.0000 | inconclusive |
| 12 | attention | attention, self only | 3.946 | 3.974 | -0.027 | [-0.067, +0.008] | 0.4088 | inconclusive |
| 24 | attention | attention, self only | 4.461 | 4.482 | -0.020 | [-0.096, +0.045] | 1.0000 | inconclusive |

## lgbm_vs_attn

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | attention | 2.226 | 2.147 | +0.079 | [+0.046, +0.119] | 0.0005 | B better |
| 3 | LightGBM | attention | 2.825 | 2.869 | -0.043 | [-0.113, +0.017] | 0.3608 | inconclusive |
| 6 | LightGBM | attention | 3.377 | 3.468 | -0.091 | [-0.187, -0.014] | 0.1444 | inconclusive |
| 12 | LightGBM | attention | 3.919 | 3.946 | -0.027 | [-0.115, +0.042] | 0.5521 | inconclusive |
| 24 | LightGBM | attention | 4.344 | 4.461 | -0.118 | [-0.238, -0.028] | 0.1444 | inconclusive |

## blend_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | blend (LightGBM + attention) | ridge | 2.142 | 3.179 | -1.038 | [-1.557, -0.666] | 0.0005 | A better (5/5 seeds better) |
| 3 | blend (LightGBM + attention) | ridge | 2.803 | 3.462 | -0.658 | [-0.888, -0.487] | 0.0005 | A better (5/5 seeds better) |
| 6 | blend (LightGBM + attention) | ridge | 3.351 | 3.997 | -0.646 | [-0.874, -0.480] | 0.0005 | A better (5/5 seeds better) |
| 12 | blend (LightGBM + attention) | ridge | 3.876 | 4.369 | -0.493 | [-0.671, -0.360] | 0.0005 | A better (5/5 seeds better) |
| 24 | blend (LightGBM + attention) | ridge | 4.351 | 4.559 | -0.208 | [-0.352, -0.091] | 0.0009 | A better (5/5 seeds better) |

## lgbm_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | ridge | 2.226 | 3.179 | -0.953 | [-1.474, -0.592] | 0.0005 | A better (5/5 seeds better) |
| 3 | LightGBM | ridge | 2.825 | 3.462 | -0.636 | [-0.885, -0.451] | 0.0005 | A better (5/5 seeds better) |
| 6 | LightGBM | ridge | 3.377 | 3.997 | -0.620 | [-0.871, -0.444] | 0.0005 | A better (5/5 seeds better) |
| 12 | LightGBM | ridge | 3.919 | 4.369 | -0.450 | [-0.664, -0.295] | 0.0005 | A better (5/5 seeds better) |
| 24 | LightGBM | ridge | 4.344 | 4.559 | -0.216 | [-0.384, -0.096] | 0.0042 | A better (5/5 seeds better) |

## attn_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | ridge | 2.147 | 3.179 | -1.032 | [-1.553, -0.662] | 0.0005 | A better (5/5 seeds better) |
| 3 | attention | ridge | 2.869 | 3.462 | -0.593 | [-0.799, -0.441] | 0.0005 | A better (5/5 seeds better) |
| 6 | attention | ridge | 3.468 | 3.997 | -0.529 | [-0.704, -0.403] | 0.0005 | A better (5/5 seeds better) |
| 12 | attention | ridge | 3.946 | 4.369 | -0.423 | [-0.569, -0.312] | 0.0005 | A better (5/5 seeds better) |
| 24 | attention | ridge | 4.461 | 4.559 | -0.098 | [-0.239, +0.033] | 0.1566 | inconclusive (4/5 seeds better) |

## v1_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | v1 GINEConv-GRU | ridge | 2.348 | 3.179 | -0.831 | [-1.329, -0.485] | 0.0005 | A better (5/5 seeds better) |
| 3 | v1 GINEConv-GRU | ridge | 2.959 | 3.462 | -0.502 | [-0.718, -0.337] | 0.0005 | A better (5/5 seeds better) |
| 6 | v1 GINEConv-GRU | ridge | 3.536 | 3.997 | -0.462 | [-0.674, -0.303] | 0.0005 | A better (5/5 seeds better) |
| 12 | v1 GINEConv-GRU | ridge | 4.015 | 4.369 | -0.354 | [-0.546, -0.216] | 0.0005 | A better (5/5 seeds better) |
| 24 | v1 GINEConv-GRU | ridge | 4.506 | 4.559 | -0.053 | [-0.187, +0.069] | 0.4398 | inconclusive (5/5 seeds better) |
