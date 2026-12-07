# London protocol v3 comparisons (2025, frozen models, weather inputs = previous day's IFS forecast instead of ERA5)

Differences are A minus B in MAE (µg/m³) on identical pairs, 5-seed ensembles; negative means A is better. 95% CI from 7-day block bootstrap; p from 7-day sign-flip test, Holm-adjusted within each family.

## blend_vs_v1 (primary)

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | blend (LightGBM + attention) | v1 GINEConv-GRU | 2.146 | 2.354 | -0.208 | [-0.269, -0.165] | 0.0005 | A better |
| 3 | blend (LightGBM + attention) | v1 GINEConv-GRU | 2.805 | 2.958 | -0.153 | [-0.190, -0.123] | 0.0005 | A better |
| 6 | blend (LightGBM + attention) | v1 GINEConv-GRU | 3.349 | 3.528 | -0.179 | [-0.230, -0.137] | 0.0005 | A better |
| 12 | blend (LightGBM + attention) | v1 GINEConv-GRU | 3.871 | 4.014 | -0.143 | [-0.209, -0.087] | 0.0005 | A better |
| 24 | blend (LightGBM + attention) | v1 GINEConv-GRU | 4.348 | 4.513 | -0.165 | [-0.241, -0.106] | 0.0005 | A better |

## lgbm_vs_v1

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | v1 GINEConv-GRU | 2.223 | 2.354 | -0.131 | [-0.182, -0.091] | 0.0005 | A better |
| 3 | LightGBM | v1 GINEConv-GRU | 2.818 | 2.958 | -0.140 | [-0.212, -0.086] | 0.0005 | A better |
| 6 | LightGBM | v1 GINEConv-GRU | 3.372 | 3.528 | -0.156 | [-0.230, -0.093] | 0.0005 | A better |
| 12 | LightGBM | v1 GINEConv-GRU | 3.909 | 4.014 | -0.105 | [-0.200, -0.029] | 0.0198 | A better |
| 24 | LightGBM | v1 GINEConv-GRU | 4.335 | 4.513 | -0.178 | [-0.322, -0.084] | 0.0050 | A better |

## attn_vs_v1

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | v1 GINEConv-GRU | 2.152 | 2.354 | -0.202 | [-0.262, -0.158] | 0.0005 | A better |
| 3 | attention | v1 GINEConv-GRU | 2.872 | 2.958 | -0.086 | [-0.124, -0.052] | 0.0005 | A better |
| 6 | attention | v1 GINEConv-GRU | 3.468 | 3.528 | -0.061 | [-0.109, -0.008] | 0.0780 | inconclusive |
| 12 | attention | v1 GINEConv-GRU | 3.944 | 4.014 | -0.070 | [-0.129, -0.004] | 0.0780 | inconclusive |
| 24 | attention | v1 GINEConv-GRU | 4.465 | 4.513 | -0.048 | [-0.096, -0.001] | 0.0780 | inconclusive |

## attn_vs_attn_self

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | attention, self only | 2.152 | 2.301 | -0.149 | [-0.192, -0.112] | 0.0005 | A better |
| 3 | attention | attention, self only | 2.872 | 2.886 | -0.014 | [-0.045, +0.021] | 1.0000 | inconclusive |
| 6 | attention | attention, self only | 3.468 | 3.474 | -0.007 | [-0.032, +0.018] | 1.0000 | inconclusive |
| 12 | attention | attention, self only | 3.944 | 3.969 | -0.025 | [-0.062, +0.009] | 0.4648 | inconclusive |
| 24 | attention | attention, self only | 4.465 | 4.479 | -0.014 | [-0.083, +0.049] | 1.0000 | inconclusive |

## lgbm_vs_attn

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | attention | 2.223 | 2.152 | +0.071 | [+0.043, +0.103] | 0.0005 | B better |
| 3 | LightGBM | attention | 2.818 | 2.872 | -0.054 | [-0.131, +0.011] | 0.2860 | inconclusive |
| 6 | LightGBM | attention | 3.372 | 3.468 | -0.095 | [-0.198, -0.023] | 0.1084 | inconclusive |
| 12 | LightGBM | attention | 3.909 | 3.944 | -0.035 | [-0.125, +0.041] | 0.4632 | inconclusive |
| 24 | LightGBM | attention | 4.335 | 4.465 | -0.130 | [-0.265, -0.030] | 0.1113 | inconclusive |

## blend_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | blend (LightGBM + attention) | ridge | 2.146 | 3.165 | -1.019 | [-1.530, -0.654] | 0.0005 | A better (5/5 seeds better) |
| 3 | blend (LightGBM + attention) | ridge | 2.805 | 3.452 | -0.647 | [-0.874, -0.478] | 0.0005 | A better (5/5 seeds better) |
| 6 | blend (LightGBM + attention) | ridge | 3.349 | 3.995 | -0.646 | [-0.872, -0.481] | 0.0005 | A better (5/5 seeds better) |
| 12 | blend (LightGBM + attention) | ridge | 3.871 | 4.368 | -0.497 | [-0.682, -0.361] | 0.0005 | A better (5/5 seeds better) |
| 24 | blend (LightGBM + attention) | ridge | 4.348 | 4.552 | -0.203 | [-0.351, -0.082] | 0.0021 | A better (5/5 seeds better) |

## lgbm_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | ridge | 2.223 | 3.165 | -0.942 | [-1.458, -0.583] | 0.0005 | A better (5/5 seeds better) |
| 3 | LightGBM | ridge | 2.818 | 3.452 | -0.634 | [-0.888, -0.447] | 0.0005 | A better (5/5 seeds better) |
| 6 | LightGBM | ridge | 3.372 | 3.995 | -0.623 | [-0.875, -0.445] | 0.0005 | A better (5/5 seeds better) |
| 12 | LightGBM | ridge | 3.909 | 4.368 | -0.459 | [-0.677, -0.294] | 0.0005 | A better (5/5 seeds better) |
| 24 | LightGBM | ridge | 4.335 | 4.552 | -0.216 | [-0.393, -0.088] | 0.0076 | A better (5/5 seeds better) |

## attn_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | ridge | 2.152 | 3.165 | -1.013 | [-1.524, -0.648] | 0.0005 | A better (5/5 seeds better) |
| 3 | attention | ridge | 2.872 | 3.452 | -0.580 | [-0.781, -0.432] | 0.0005 | A better (5/5 seeds better) |
| 6 | attention | ridge | 3.468 | 3.995 | -0.528 | [-0.704, -0.399] | 0.0005 | A better (5/5 seeds better) |
| 12 | attention | ridge | 3.944 | 4.368 | -0.424 | [-0.575, -0.306] | 0.0005 | A better (5/5 seeds better) |
| 24 | attention | ridge | 4.465 | 4.552 | -0.087 | [-0.221, +0.049] | 0.2242 | inconclusive (3/5 seeds better) |

## v1_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | v1 GINEConv-GRU | ridge | 2.354 | 3.165 | -0.811 | [-1.296, -0.467] | 0.0005 | A better (5/5 seeds better) |
| 3 | v1 GINEConv-GRU | ridge | 2.958 | 3.452 | -0.494 | [-0.706, -0.335] | 0.0005 | A better (5/5 seeds better) |
| 6 | v1 GINEConv-GRU | ridge | 3.528 | 3.995 | -0.467 | [-0.677, -0.310] | 0.0005 | A better (5/5 seeds better) |
| 12 | v1 GINEConv-GRU | ridge | 4.014 | 4.368 | -0.354 | [-0.544, -0.214] | 0.0005 | A better (5/5 seeds better) |
| 24 | v1 GINEConv-GRU | ridge | 4.513 | 4.552 | -0.038 | [-0.173, +0.091] | 0.5861 | inconclusive (5/5 seeds better) |
