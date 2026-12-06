# London protocol v3 comparisons (2024 validation)

Differences are A minus B in MAE (µg/m³) on identical pairs, 5-seed ensembles; negative means A is better. 95% CI from 7-day block bootstrap; p from 7-day sign-flip test, Holm-adjusted within each family.

Validation also chose every model's settings and stopping point, so these numbers are optimistic for all models and decide only which candidates go forward.

## blend_vs_v1 (primary)

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | blend (LightGBM + attention) | v1 GINEConv-GRU | 1.906 | 2.128 | -0.222 | [-0.268, -0.183] | 0.0005 | A better |
| 3 | blend (LightGBM + attention) | v1 GINEConv-GRU | 2.516 | 2.683 | -0.167 | [-0.199, -0.142] | 0.0005 | A better |
| 6 | blend (LightGBM + attention) | v1 GINEConv-GRU | 3.010 | 3.117 | -0.107 | [-0.137, -0.079] | 0.0005 | A better |
| 12 | blend (LightGBM + attention) | v1 GINEConv-GRU | 3.422 | 3.478 | -0.056 | [-0.096, -0.013] | 0.0154 | A better |
| 24 | blend (LightGBM + attention) | v1 GINEConv-GRU | 3.717 | 3.768 | -0.051 | [-0.093, -0.012] | 0.0161 | A better |

## lgbm_vs_v1

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | v1 GINEConv-GRU | 2.010 | 2.128 | -0.118 | [-0.139, -0.096] | 0.0005 | A better |
| 3 | LightGBM | v1 GINEConv-GRU | 2.579 | 2.683 | -0.104 | [-0.140, -0.071] | 0.0005 | A better |
| 6 | LightGBM | v1 GINEConv-GRU | 3.042 | 3.117 | -0.075 | [-0.117, -0.033] | 0.0033 | A better |
| 12 | LightGBM | v1 GINEConv-GRU | 3.479 | 3.478 | +0.001 | [-0.044, +0.049] | 1.0000 | inconclusive |
| 24 | LightGBM | v1 GINEConv-GRU | 3.764 | 3.768 | -0.004 | [-0.065, +0.064] | 1.0000 | inconclusive |

## attn_vs_v1

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | v1 GINEConv-GRU | 1.907 | 2.128 | -0.221 | [-0.270, -0.181] | 0.0005 | A better |
| 3 | attention | v1 GINEConv-GRU | 2.532 | 2.683 | -0.151 | [-0.185, -0.127] | 0.0005 | A better |
| 6 | attention | v1 GINEConv-GRU | 3.062 | 3.117 | -0.055 | [-0.084, -0.028] | 0.0036 | A better |
| 12 | attention | v1 GINEConv-GRU | 3.449 | 3.478 | -0.029 | [-0.072, +0.019] | 0.4742 | inconclusive |
| 24 | attention | v1 GINEConv-GRU | 3.741 | 3.768 | -0.027 | [-0.077, +0.023] | 0.4742 | inconclusive |

## attn_vs_attn_self

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | attention, self only | 1.907 | 2.080 | -0.173 | [-0.214, -0.136] | 0.0005 | A better |
| 3 | attention | attention, self only | 2.532 | 2.622 | -0.090 | [-0.108, -0.071] | 0.0005 | A better |
| 6 | attention | attention, self only | 3.062 | 3.068 | -0.006 | [-0.036, +0.029] | 1.0000 | inconclusive |
| 12 | attention | attention, self only | 3.449 | 3.434 | +0.015 | [-0.025, +0.070] | 1.0000 | inconclusive |
| 24 | attention | attention, self only | 3.741 | 3.740 | +0.001 | [-0.043, +0.054] | 1.0000 | inconclusive |

## lgbm_vs_attn

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | attention | 2.010 | 1.907 | +0.103 | [+0.070, +0.154] | 0.0005 | B better |
| 3 | LightGBM | attention | 2.579 | 2.532 | +0.047 | [+0.017, +0.085] | 0.0260 | B better |
| 6 | LightGBM | attention | 3.042 | 3.062 | -0.020 | [-0.065, +0.026] | 0.7745 | inconclusive |
| 12 | LightGBM | attention | 3.479 | 3.449 | +0.030 | [-0.009, +0.073] | 0.6683 | inconclusive |
| 24 | LightGBM | attention | 3.764 | 3.741 | +0.024 | [-0.056, +0.107] | 0.7745 | inconclusive |

## blend_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | blend (LightGBM + attention) | ridge | 1.906 | 2.402 | -0.496 | [-0.626, -0.396] | 0.0005 | A better (5/5 seeds better) |
| 3 | blend (LightGBM + attention) | ridge | 2.516 | 2.960 | -0.444 | [-0.554, -0.360] | 0.0005 | A better (5/5 seeds better) |
| 6 | blend (LightGBM + attention) | ridge | 3.010 | 3.406 | -0.397 | [-0.492, -0.316] | 0.0005 | A better (5/5 seeds better) |
| 12 | blend (LightGBM + attention) | ridge | 3.422 | 3.736 | -0.314 | [-0.404, -0.237] | 0.0005 | A better (5/5 seeds better) |
| 24 | blend (LightGBM + attention) | ridge | 3.717 | 3.919 | -0.203 | [-0.287, -0.128] | 0.0005 | A better (5/5 seeds better) |

## lgbm_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | ridge | 2.010 | 2.402 | -0.392 | [-0.497, -0.317] | 0.0005 | A better (5/5 seeds better) |
| 3 | LightGBM | ridge | 2.579 | 2.960 | -0.381 | [-0.486, -0.297] | 0.0005 | A better (5/5 seeds better) |
| 6 | LightGBM | ridge | 3.042 | 3.406 | -0.364 | [-0.464, -0.279] | 0.0005 | A better (5/5 seeds better) |
| 12 | LightGBM | ridge | 3.479 | 3.736 | -0.257 | [-0.347, -0.182] | 0.0005 | A better (5/5 seeds better) |
| 24 | LightGBM | ridge | 3.764 | 3.919 | -0.155 | [-0.218, -0.096] | 0.0005 | A better (5/5 seeds better) |

## attn_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | ridge | 1.907 | 2.402 | -0.495 | [-0.627, -0.394] | 0.0005 | A better (5/5 seeds better) |
| 3 | attention | ridge | 2.532 | 2.960 | -0.428 | [-0.536, -0.345] | 0.0005 | A better (5/5 seeds better) |
| 6 | attention | ridge | 3.062 | 3.406 | -0.344 | [-0.428, -0.271] | 0.0005 | A better (5/5 seeds better) |
| 12 | attention | ridge | 3.449 | 3.736 | -0.287 | [-0.376, -0.206] | 0.0005 | A better (5/5 seeds better) |
| 24 | attention | ridge | 3.741 | 3.919 | -0.179 | [-0.290, -0.080] | 0.0005 | A better (5/5 seeds better) |

## v1_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | v1 GINEConv-GRU | ridge | 2.128 | 2.402 | -0.274 | [-0.369, -0.205] | 0.0005 | A better (5/5 seeds better) |
| 3 | v1 GINEConv-GRU | ridge | 2.683 | 2.960 | -0.277 | [-0.362, -0.205] | 0.0005 | A better (5/5 seeds better) |
| 6 | v1 GINEConv-GRU | ridge | 3.117 | 3.406 | -0.289 | [-0.382, -0.205] | 0.0005 | A better (5/5 seeds better) |
| 12 | v1 GINEConv-GRU | ridge | 3.478 | 3.736 | -0.258 | [-0.371, -0.163] | 0.0005 | A better (5/5 seeds better) |
| 24 | v1 GINEConv-GRU | ridge | 3.768 | 3.919 | -0.151 | [-0.251, -0.068] | 0.0005 | A better (5/5 seeds better) |
