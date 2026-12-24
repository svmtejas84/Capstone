# Protocol v4, Bengaluru: validation (selection data)

MAE in µg/m³, 5-seed ensembles on the station-hours every model scores. A − B < 0 means ST-PIGNN v2 is better. CI: 7-day block bootstrap; p: sign-flip, Holm over the 5 horizons. "A better" needs CI < 0, Holm p < 0.05 and 5/5 v2 seeds better than the baseline ensemble.

## MAE by model

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| ST-PIGNN v2 | 9.393 | 11.139 | 12.711 | 14.101 | 12.521 |
| ST-PIGNN v2, local graph only | 9.381 | 11.407 | 12.472 | 13.555 | 12.345 |
| ST-PIGNN v1 + daily lag | 7.948 | 9.520 | 10.332 | 10.774 | 11.059 |
| attention | 8.545 | 10.836 | 12.425 | 13.897 | 11.623 |
| LightGBM | 7.273 | 8.685 | 9.571 | 10.146 | 10.652 |
| LightGBM + attention blend | 7.273 | 8.685 | 9.571 | 10.146 | 10.615 |
| DCRNN | 8.497 | 10.947 | 12.698 | 13.582 | 11.464 |
| Graph WaveNet | 8.216 | 10.994 | 12.940 | 14.584 | 12.656 |
| ridge | 8.696 | 11.022 | 12.707 | 13.170 | 11.628 |

Pairs per horizon: 26509, 26010, 25457, 24695, 23817.

## v2 vs best baseline (primary)

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM | +2.119 | [+1.646, +2.548] | 0.000 | 0/5 | B better |
| 3 h | LightGBM | +2.454 | [+1.974, +3.038] | 0.000 | 0/5 | B better |
| 6 h | LightGBM | +3.140 | [+2.563, +3.716] | 0.000 | 0/5 | B better |
| 12 h | LightGBM | +3.956 | [+3.100, +4.798] | 0.000 | 0/5 | B better |
| 24 h | LightGBM + attention blend | +1.906 | [+1.300, +2.443] | 0.000 | 0/5 | B better |

## v2 vs ST-PIGNN v1 + daily lag

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ST-PIGNN v1 + daily lag | +1.445 | [+0.995, +1.829] | 0.001 | 0/5 | B better |
| 3 h | ST-PIGNN v1 + daily lag | +1.618 | [+1.149, +2.186] | 0.001 | 0/5 | B better |
| 6 h | ST-PIGNN v1 + daily lag | +2.379 | [+1.766, +2.945] | 0.000 | 0/5 | B better |
| 12 h | ST-PIGNN v1 + daily lag | +3.327 | [+2.522, +4.114] | 0.000 | 0/5 | B better |
| 24 h | ST-PIGNN v1 + daily lag | +1.463 | [+0.860, +1.955] | 0.001 | 0/5 | B better |

## v2 vs attention

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | attention | +0.847 | [+0.496, +1.149] | 0.002 | 0/5 | B better |
| 3 h | attention | +0.302 | [-0.050, +0.775] | 0.436 | 0/5 | inconclusive |
| 6 h | attention | +0.286 | [-0.093, +0.618] | 0.436 | 0/5 | inconclusive |
| 12 h | attention | +0.204 | [-0.221, +0.517] | 0.436 | 0/5 | inconclusive |
| 24 h | attention | +0.898 | [+0.476, +1.265] | 0.003 | 0/5 | B better |

## v2 vs LightGBM

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM | +2.119 | [+1.646, +2.548] | 0.000 | 0/5 | B better |
| 3 h | LightGBM | +2.454 | [+1.974, +3.038] | 0.000 | 0/5 | B better |
| 6 h | LightGBM | +3.140 | [+2.563, +3.716] | 0.000 | 0/5 | B better |
| 12 h | LightGBM | +3.956 | [+3.100, +4.798] | 0.000 | 0/5 | B better |
| 24 h | LightGBM | +1.869 | [+1.252, +2.420] | 0.000 | 0/5 | B better |

## v2 vs LightGBM + attention blend

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM + attention blend | +2.119 | [+1.646, +2.548] | 0.000 | 0/5 | B better |
| 3 h | LightGBM + attention blend | +2.454 | [+1.974, +3.038] | 0.000 | 0/5 | B better |
| 6 h | LightGBM + attention blend | +3.140 | [+2.563, +3.716] | 0.000 | 0/5 | B better |
| 12 h | LightGBM + attention blend | +3.956 | [+3.100, +4.798] | 0.000 | 0/5 | B better |
| 24 h | LightGBM + attention blend | +1.906 | [+1.300, +2.443] | 0.000 | 0/5 | B better |

## v2 vs DCRNN

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | DCRNN | +0.895 | [+0.556, +1.224] | 0.002 | 0/5 | B better |
| 3 h | DCRNN | +0.192 | [-0.185, +0.705] | 0.868 | 0/5 | inconclusive |
| 6 h | DCRNN | +0.012 | [-0.220, +0.240] | 0.923 | 0/5 | inconclusive |
| 12 h | DCRNN | +0.519 | [+0.133, +0.842] | 0.046 | 0/5 | B better |
| 24 h | DCRNN | +1.057 | [+0.710, +1.378] | 0.000 | 0/5 | B better |

## v2 vs Graph WaveNet

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | Graph WaveNet | +1.176 | [+0.763, +1.535] | 0.002 | 0/5 | B better |
| 3 h | Graph WaveNet | +0.144 | [-0.214, +0.662] | 1.000 | 0/5 | inconclusive |
| 6 h | Graph WaveNet | -0.230 | [-0.618, +0.046] | 0.499 | 2/5 | inconclusive |
| 12 h | Graph WaveNet | -0.483 | [-0.838, -0.187] | 0.065 | 1/5 | inconclusive |
| 24 h | Graph WaveNet | -0.135 | [-0.542, +0.274] | 1.000 | 0/5 | inconclusive |

## v2 vs ridge

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ridge | +0.696 | [+0.276, +1.041] | 0.022 | 0/5 | B better |
| 3 h | ridge | +0.116 | [-0.266, +0.608] | 1.000 | 0/5 | inconclusive |
| 6 h | ridge | +0.004 | [-0.396, +0.349] | 1.000 | 0/5 | inconclusive |
| 12 h | ridge | +0.931 | [+0.357, +1.430] | 0.022 | 0/5 | B better |
| 24 h | ridge | +0.893 | [+0.359, +1.325] | 0.018 | 0/5 | B better |

## v2 vs local-only control

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ST-PIGNN v2, local graph only | +0.012 | [-0.138, +0.197] | 0.893 | 2/5 | inconclusive |
| 3 h | ST-PIGNN v2, local graph only | -0.268 | [-0.446, -0.051] | 0.071 | 1/5 | inconclusive |
| 6 h | ST-PIGNN v2, local graph only | +0.239 | [+0.132, +0.353] | 0.002 | 0/5 | B better |
| 12 h | ST-PIGNN v2, local graph only | +0.547 | [+0.423, +0.727] | 0.000 | 0/5 | B better |
| 24 h | ST-PIGNN v2, local graph only | +0.176 | [+0.026, +0.336] | 0.073 | 0/5 | inconclusive |
