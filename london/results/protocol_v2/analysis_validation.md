# London protocol v2 comparisons (2023 validation)

Differences are A minus B in MAE (µg/m³) on identical pairs, 5-seed ensembles; negative means A is better. 95% CI from 7-day block bootstrap; p from 7-day sign-flip test, Holm-adjusted within each family.

Validation also chose every model's settings and stopping point, so these numbers are optimistic for all models and decide only which candidates go forward.

## lgbm_vs_v1

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | v1 GINEConv-GRU | 1.938 | 2.048 | -0.110 | [-0.129, -0.090] | 0.0005 | A better |
| 3 | LightGBM | v1 GINEConv-GRU | 2.517 | 2.617 | -0.099 | [-0.129, -0.073] | 0.0005 | A better |
| 6 | LightGBM | v1 GINEConv-GRU | 2.938 | 3.081 | -0.143 | [-0.199, -0.095] | 0.0005 | A better |
| 12 | LightGBM | v1 GINEConv-GRU | 3.330 | 3.414 | -0.085 | [-0.149, -0.034] | 0.0100 | A better |
| 24 | LightGBM | v1 GINEConv-GRU | 3.665 | 3.670 | -0.005 | [-0.068, +0.061] | 0.9022 | inconclusive |

## attn_vs_v1

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | v1 GINEConv-GRU | 1.863 | 2.048 | -0.185 | [-0.210, -0.163] | 0.0005 | A better |
| 3 | attention | v1 GINEConv-GRU | 2.520 | 2.617 | -0.097 | [-0.122, -0.073] | 0.0005 | A better |
| 6 | attention | v1 GINEConv-GRU | 3.046 | 3.081 | -0.035 | [-0.067, -0.005] | 0.1806 | inconclusive |
| 12 | attention | v1 GINEConv-GRU | 3.410 | 3.414 | -0.004 | [-0.052, +0.049] | 0.8760 | inconclusive |
| 24 | attention | v1 GINEConv-GRU | 3.707 | 3.670 | +0.037 | [-0.025, +0.105] | 0.5351 | inconclusive |

## attn_vs_attn_self

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | attention, self only | 1.863 | 2.001 | -0.138 | [-0.159, -0.118] | 0.0005 | A better |
| 3 | attention | attention, self only | 2.520 | 2.586 | -0.066 | [-0.090, -0.041] | 0.0005 | A better |
| 6 | attention | attention, self only | 3.046 | 3.040 | +0.006 | [-0.024, +0.038] | 0.7279 | inconclusive |
| 12 | attention | attention, self only | 3.410 | 3.385 | +0.025 | [-0.010, +0.064] | 0.4406 | inconclusive |
| 24 | attention | attention, self only | 3.707 | 3.648 | +0.059 | [+0.007, +0.119] | 0.1059 | inconclusive |

## lgbm_vs_attn

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | attention | 1.938 | 1.863 | +0.076 | [+0.056, +0.098] | 0.0005 | B better |
| 3 | LightGBM | attention | 2.517 | 2.520 | -0.003 | [-0.035, +0.029] | 0.8762 | inconclusive |
| 6 | LightGBM | attention | 2.938 | 3.046 | -0.109 | [-0.170, -0.055] | 0.0036 | A better |
| 12 | LightGBM | attention | 3.330 | 3.410 | -0.080 | [-0.160, -0.019] | 0.1308 | inconclusive |
| 24 | LightGBM | attention | 3.665 | 3.707 | -0.041 | [-0.122, +0.044] | 0.7841 | inconclusive |

## lgbm_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | ridge | 1.938 | 2.266 | -0.327 | [-0.420, -0.256] | 0.0005 | A better (5/5 seeds better) |
| 3 | LightGBM | ridge | 2.517 | 2.917 | -0.400 | [-0.523, -0.302] | 0.0005 | A better (5/5 seeds better) |
| 6 | LightGBM | ridge | 2.938 | 3.402 | -0.464 | [-0.632, -0.339] | 0.0005 | A better (5/5 seeds better) |
| 12 | LightGBM | ridge | 3.330 | 3.699 | -0.369 | [-0.542, -0.238] | 0.0005 | A better (5/5 seeds better) |
| 24 | LightGBM | ridge | 3.665 | 3.789 | -0.124 | [-0.228, -0.029] | 0.0158 | A better (5/5 seeds better) |

## attn_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | ridge | 1.863 | 2.266 | -0.403 | [-0.511, -0.319] | 0.0005 | A better (5/5 seeds better) |
| 3 | attention | ridge | 2.520 | 2.917 | -0.397 | [-0.524, -0.295] | 0.0005 | A better (5/5 seeds better) |
| 6 | attention | ridge | 3.046 | 3.402 | -0.355 | [-0.494, -0.243] | 0.0005 | A better (5/5 seeds better) |
| 12 | attention | ridge | 3.410 | 3.699 | -0.288 | [-0.442, -0.162] | 0.0005 | A better (5/5 seeds better) |
| 24 | attention | ridge | 3.707 | 3.789 | -0.083 | [-0.204, +0.028] | 0.1510 | inconclusive (4/5 seeds better) |

## v1_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | v1 GINEConv-GRU | ridge | 2.048 | 2.266 | -0.218 | [-0.304, -0.150] | 0.0005 | A better (5/5 seeds better) |
| 3 | v1 GINEConv-GRU | ridge | 2.617 | 2.917 | -0.300 | [-0.424, -0.204] | 0.0005 | A better (5/5 seeds better) |
| 6 | v1 GINEConv-GRU | ridge | 3.081 | 3.402 | -0.321 | [-0.461, -0.207] | 0.0005 | A better (5/5 seeds better) |
| 12 | v1 GINEConv-GRU | ridge | 3.414 | 3.699 | -0.284 | [-0.428, -0.167] | 0.0005 | A better (5/5 seeds better) |
| 24 | v1 GINEConv-GRU | ridge | 3.670 | 3.789 | -0.119 | [-0.205, -0.047] | 0.0007 | A better (5/5 seeds better) |
