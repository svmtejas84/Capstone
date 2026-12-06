# London protocol v2 comparisons (POST-TEST 2024)

Differences are A minus B in MAE (µg/m³) on identical pairs, 5-seed ensembles; negative means A is better. 95% CI from 7-day block bootstrap; p from 7-day sign-flip test, Holm-adjusted within each family.

**Post-test:** these candidates were designed after 2024 was scored once under protocol v1. Treat these as supporting evidence; the clean check is 2025.

## lgbm_vs_v1

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | v1 GINEConv-GRU | 1.984 | 2.097 | -0.113 | [-0.136, -0.092] | 0.0005 | A better |
| 3 | LightGBM | v1 GINEConv-GRU | 2.576 | 2.656 | -0.080 | [-0.122, -0.045] | 0.0005 | A better |
| 6 | LightGBM | v1 GINEConv-GRU | 3.044 | 3.111 | -0.067 | [-0.110, -0.025] | 0.0066 | A better |
| 12 | LightGBM | v1 GINEConv-GRU | 3.487 | 3.506 | -0.019 | [-0.080, +0.046] | 1.0000 | inconclusive |
| 24 | LightGBM | v1 GINEConv-GRU | 3.776 | 3.782 | -0.007 | [-0.056, +0.046] | 1.0000 | inconclusive |

## attn_vs_v1

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | v1 GINEConv-GRU | 1.897 | 2.097 | -0.199 | [-0.234, -0.172] | 0.0005 | A better |
| 3 | attention | v1 GINEConv-GRU | 2.576 | 2.656 | -0.080 | [-0.113, -0.058] | 0.0005 | A better |
| 6 | attention | v1 GINEConv-GRU | 3.105 | 3.111 | -0.007 | [-0.043, +0.022] | 0.7341 | inconclusive |
| 12 | attention | v1 GINEConv-GRU | 3.540 | 3.506 | +0.034 | [-0.019, +0.090] | 0.6499 | inconclusive |
| 24 | attention | v1 GINEConv-GRU | 3.858 | 3.782 | +0.076 | [+0.008, +0.152] | 0.1665 | inconclusive |

## attn_vs_attn_self

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | attention, self only | 1.897 | 2.046 | -0.149 | [-0.174, -0.127] | 0.0005 | A better |
| 3 | attention | attention, self only | 2.576 | 2.626 | -0.051 | [-0.073, -0.030] | 0.0005 | A better |
| 6 | attention | attention, self only | 3.105 | 3.099 | +0.006 | [-0.030, +0.041] | 0.7612 | inconclusive |
| 12 | attention | attention, self only | 3.540 | 3.488 | +0.052 | [+0.012, +0.101] | 0.0356 | B better |
| 24 | attention | attention, self only | 3.858 | 3.768 | +0.091 | [+0.039, +0.156] | 0.0084 | B better |

## lgbm_vs_attn

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | attention | 1.984 | 1.897 | +0.086 | [+0.066, +0.116] | 0.0005 | B better |
| 3 | LightGBM | attention | 2.576 | 2.576 | +0.001 | [-0.028, +0.035] | 0.9681 | inconclusive |
| 6 | LightGBM | attention | 3.044 | 3.105 | -0.060 | [-0.101, -0.014] | 0.0136 | A better |
| 12 | LightGBM | attention | 3.487 | 3.540 | -0.053 | [-0.105, +0.007] | 0.1569 | inconclusive |
| 24 | LightGBM | attention | 3.776 | 3.858 | -0.083 | [-0.160, -0.006] | 0.1569 | inconclusive |

## lgbm_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | LightGBM | ridge | 1.984 | 2.276 | -0.292 | [-0.374, -0.232] | 0.0005 | A better (5/5 seeds better) |
| 3 | LightGBM | ridge | 2.576 | 2.877 | -0.300 | [-0.398, -0.222] | 0.0005 | A better (5/5 seeds better) |
| 6 | LightGBM | ridge | 3.044 | 3.343 | -0.299 | [-0.391, -0.215] | 0.0005 | A better (5/5 seeds better) |
| 12 | LightGBM | ridge | 3.487 | 3.690 | -0.203 | [-0.276, -0.130] | 0.0005 | A better (5/5 seeds better) |
| 24 | LightGBM | ridge | 3.776 | 3.885 | -0.109 | [-0.165, -0.046] | 0.0005 | A better (5/5 seeds better) |

## attn_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | attention | ridge | 1.897 | 2.276 | -0.378 | [-0.473, -0.307] | 0.0005 | A better (5/5 seeds better) |
| 3 | attention | ridge | 2.576 | 2.877 | -0.301 | [-0.389, -0.235] | 0.0005 | A better (5/5 seeds better) |
| 6 | attention | ridge | 3.105 | 3.343 | -0.239 | [-0.319, -0.174] | 0.0005 | A better (5/5 seeds better) |
| 12 | attention | ridge | 3.540 | 3.690 | -0.150 | [-0.218, -0.086] | 0.0005 | A better (5/5 seeds better) |
| 24 | attention | ridge | 3.858 | 3.885 | -0.026 | [-0.105, +0.063] | 0.5526 | inconclusive (2/5 seeds better) |

## v1_vs_ridge

| h | A | B | MAE A | MAE B | A − B | 95% CI | Holm p | result |
|---|---|---|---|---|---|---|---|---|
| 1 | v1 GINEConv-GRU | ridge | 2.097 | 2.276 | -0.179 | [-0.246, -0.127] | 0.0005 | A better (5/5 seeds better) |
| 3 | v1 GINEConv-GRU | ridge | 2.656 | 2.877 | -0.221 | [-0.288, -0.159] | 0.0005 | A better (5/5 seeds better) |
| 6 | v1 GINEConv-GRU | ridge | 3.111 | 3.343 | -0.232 | [-0.316, -0.150] | 0.0005 | A better (5/5 seeds better) |
| 12 | v1 GINEConv-GRU | ridge | 3.506 | 3.690 | -0.184 | [-0.272, -0.098] | 0.0005 | A better (5/5 seeds better) |
| 24 | v1 GINEConv-GRU | ridge | 3.782 | 3.885 | -0.102 | [-0.165, -0.042] | 0.0005 | A better (5/5 seeds better) |
