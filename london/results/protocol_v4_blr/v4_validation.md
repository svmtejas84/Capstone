# Protocol v4, Bengaluru: validation (selection data)

MAE in µg/m³, 5-seed ensembles on the station-hours every model scores. A − B < 0 means model A (named in each section) is better. CI: 7-day block bootstrap; p: sign-flip, Holm over the 5 horizons. "A better" needs CI < 0, Holm p < 0.05 and 5/5 seeds of A better than the B ensemble.

## MAE by model

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| hybrid ST-PIGNN v2 (on LightGBM) | 7.273 | 8.686 | 9.571 | 10.127 | 10.649 |
| hybrid v2, local graph only | 7.274 | 8.685 | 9.574 | 10.101 | 10.657 |
| hybrid attention (on LightGBM) | 7.274 | 8.687 | 9.577 | 10.126 | 10.657 |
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

## hybrid ST-PIGNN v2 (on LightGBM) vs best baseline (primary)

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM | -0.000 | [-0.006, +0.005] | 1.000 | 2/5 | inconclusive |
| 3 h | LightGBM | +0.001 | [-0.013, +0.013] | 1.000 | 2/5 | inconclusive |
| 6 h | LightGBM | +0.001 | [-0.013, +0.013] | 1.000 | 2/5 | inconclusive |
| 12 h | LightGBM | -0.019 | [-0.059, +0.013] | 1.000 | 3/5 | inconclusive |
| 24 h | LightGBM + attention blend | +0.034 | [-0.009, +0.078] | 1.000 | 0/5 | inconclusive |

## ST-PIGNN v2 alone vs best baseline (pre-registered claim)

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM | +2.119 | [+1.646, +2.548] | 0.000 | 0/5 | B better |
| 3 h | LightGBM | +2.454 | [+1.974, +3.038] | 0.000 | 0/5 | B better |
| 6 h | LightGBM | +3.140 | [+2.563, +3.716] | 0.000 | 0/5 | B better |
| 12 h | LightGBM | +3.956 | [+3.100, +4.798] | 0.000 | 0/5 | B better |
| 24 h | LightGBM + attention blend | +1.906 | [+1.300, +2.443] | 0.000 | 0/5 | B better |

## hybrid v2 vs hybrid local-only control

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | hybrid v2, local graph only | -0.001 | [-0.003, +0.001] | 0.892 | 3/5 | inconclusive |
| 3 h | hybrid v2, local graph only | +0.001 | [-0.004, +0.005] | 0.892 | 2/5 | inconclusive |
| 6 h | hybrid v2, local graph only | -0.003 | [-0.008, +0.001] | 0.892 | 3/5 | inconclusive |
| 12 h | hybrid v2, local graph only | +0.025 | [+0.011, +0.041] | 0.016 | 1/5 | B better |
| 24 h | hybrid v2, local graph only | -0.007 | [-0.020, +0.004] | 0.892 | 4/5 | inconclusive |

## hybrid v2 vs hybrid attention control

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | hybrid attention (on LightGBM) | -0.001 | [-0.003, +0.001] | 0.983 | 2/5 | inconclusive |
| 3 h | hybrid attention (on LightGBM) | -0.001 | [-0.003, +0.001] | 0.983 | 3/5 | inconclusive |
| 6 h | hybrid attention (on LightGBM) | -0.006 | [-0.008, -0.004] | 0.000 | 4/5 | inconclusive |
| 12 h | hybrid attention (on LightGBM) | +0.001 | [-0.005, +0.010] | 0.983 | 2/5 | inconclusive |
| 24 h | hybrid attention (on LightGBM) | -0.007 | [-0.013, -0.003] | 0.022 | 4/5 | inconclusive |

## hybrid ST-PIGNN v2 (on LightGBM) vs ST-PIGNN v1 + daily lag

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ST-PIGNN v1 + daily lag | -0.675 | [-0.779, -0.591] | 0.000 | 5/5 | A better |
| 3 h | ST-PIGNN v1 + daily lag | -0.835 | [-0.947, -0.745] | 0.000 | 5/5 | A better |
| 6 h | ST-PIGNN v1 + daily lag | -0.760 | [-0.875, -0.653] | 0.000 | 5/5 | A better |
| 12 h | ST-PIGNN v1 + daily lag | -0.648 | [-0.796, -0.494] | 0.000 | 5/5 | A better |
| 24 h | ST-PIGNN v1 + daily lag | -0.409 | [-0.569, -0.251] | 0.001 | 5/5 | A better |

## hybrid ST-PIGNN v2 (on LightGBM) vs attention

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | attention | -1.272 | [-1.575, -1.007] | 0.000 | 5/5 | A better |
| 3 h | attention | -2.151 | [-2.614, -1.748] | 0.000 | 5/5 | A better |
| 6 h | attention | -2.854 | [-3.343, -2.407] | 0.000 | 5/5 | A better |
| 12 h | attention | -3.771 | [-4.581, -3.039] | 0.000 | 5/5 | A better |
| 24 h | attention | -0.974 | [-1.442, -0.517] | 0.000 | 5/5 | A better |

## hybrid ST-PIGNN v2 (on LightGBM) vs LightGBM

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM | -0.000 | [-0.006, +0.005] | 1.000 | 2/5 | inconclusive |
| 3 h | LightGBM | +0.001 | [-0.013, +0.013] | 1.000 | 2/5 | inconclusive |
| 6 h | LightGBM | +0.001 | [-0.013, +0.013] | 1.000 | 2/5 | inconclusive |
| 12 h | LightGBM | -0.019 | [-0.059, +0.013] | 1.000 | 3/5 | inconclusive |
| 24 h | LightGBM | -0.002 | [-0.041, +0.036] | 1.000 | 2/5 | inconclusive |

## hybrid ST-PIGNN v2 (on LightGBM) vs LightGBM + attention blend

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM + attention blend | -0.000 | [-0.006, +0.005] | 1.000 | 2/5 | inconclusive |
| 3 h | LightGBM + attention blend | +0.001 | [-0.013, +0.013] | 1.000 | 2/5 | inconclusive |
| 6 h | LightGBM + attention blend | +0.001 | [-0.013, +0.013] | 1.000 | 2/5 | inconclusive |
| 12 h | LightGBM + attention blend | -0.019 | [-0.059, +0.013] | 1.000 | 3/5 | inconclusive |
| 24 h | LightGBM + attention blend | +0.034 | [-0.009, +0.078] | 1.000 | 0/5 | inconclusive |

## hybrid ST-PIGNN v2 (on LightGBM) vs DCRNN

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | DCRNN | -1.224 | [-1.499, -0.971] | 0.000 | 5/5 | A better |
| 3 h | DCRNN | -2.262 | [-2.699, -1.852] | 0.000 | 5/5 | A better |
| 6 h | DCRNN | -3.127 | [-3.670, -2.607] | 0.000 | 5/5 | A better |
| 12 h | DCRNN | -3.456 | [-4.117, -2.824] | 0.000 | 5/5 | A better |
| 24 h | DCRNN | -0.815 | [-1.138, -0.442] | 0.000 | 5/5 | A better |

## hybrid ST-PIGNN v2 (on LightGBM) vs Graph WaveNet

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | Graph WaveNet | -0.943 | [-1.120, -0.773] | 0.000 | 5/5 | A better |
| 3 h | Graph WaveNet | -2.309 | [-2.800, -1.867] | 0.000 | 5/5 | A better |
| 6 h | Graph WaveNet | -3.369 | [-3.952, -2.869] | 0.000 | 5/5 | A better |
| 12 h | Graph WaveNet | -4.457 | [-5.465, -3.521] | 0.000 | 5/5 | A better |
| 24 h | Graph WaveNet | -2.007 | [-2.756, -1.187] | 0.000 | 5/5 | A better |

## hybrid ST-PIGNN v2 (on LightGBM) vs ridge

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ridge | -1.423 | [-1.634, -1.243] | 0.000 | 5/5 | A better |
| 3 h | ridge | -2.337 | [-2.664, -2.044] | 0.000 | 5/5 | A better |
| 6 h | ridge | -3.135 | [-3.588, -2.732] | 0.000 | 5/5 | A better |
| 12 h | ridge | -3.044 | [-3.557, -2.539] | 0.000 | 5/5 | A better |
| 24 h | ridge | -0.979 | [-1.234, -0.717] | 0.000 | 5/5 | A better |

## v2 alone vs local-only control

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ST-PIGNN v2, local graph only | +0.012 | [-0.138, +0.197] | 0.893 | 2/5 | inconclusive |
| 3 h | ST-PIGNN v2, local graph only | -0.268 | [-0.446, -0.051] | 0.071 | 1/5 | inconclusive |
| 6 h | ST-PIGNN v2, local graph only | +0.239 | [+0.132, +0.353] | 0.002 | 0/5 | B better |
| 12 h | ST-PIGNN v2, local graph only | +0.547 | [+0.423, +0.727] | 0.000 | 0/5 | B better |
| 24 h | ST-PIGNN v2, local graph only | +0.176 | [+0.026, +0.336] | 0.073 | 0/5 | inconclusive |
