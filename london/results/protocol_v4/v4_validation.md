# Protocol v4, London: validation (selection data)

MAE in µg/m³, 5-seed ensembles on the station-hours every model scores. A − B < 0 means model A (named in each section) is better. CI: 7-day block bootstrap; p: sign-flip, Holm over the 5 horizons. "A better" needs CI < 0, Holm p < 0.05 and 5/5 seeds of A better than the B ensemble.

## MAE by model

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| hybrid ST-PIGNN v2 (on LightGBM) | 2.058 | 2.601 | 3.115 | 3.647 | 4.195 |
| hybrid v2, local graph only | 2.067 | 2.598 | 3.115 | 3.661 | 4.185 |
| hybrid attention (on LightGBM) | 2.060 | 2.592 | 3.105 | 3.638 | 4.194 |
| ST-PIGNN v2 | 1.971 | 2.528 | 3.142 | 3.677 | 4.319 |
| ST-PIGNN v2, local graph only | 2.042 | 2.586 | 3.118 | 3.705 | 4.243 |
| ST-PIGNN v1 + daily lag | 2.231 | 2.785 | 3.304 | 3.832 | 4.322 |
| attention | 1.995 | 2.581 | 3.144 | 3.706 | 4.236 |
| LightGBM | 2.080 | 2.624 | 3.126 | 3.679 | 4.204 |
| LightGBM + attention blend | 1.985 | 2.544 | 3.078 | 3.624 | 4.169 |
| DCRNN | 2.103 | 2.676 | 3.228 | 3.787 | 4.289 |
| Graph WaveNet | 2.055 | 2.637 | 3.201 | 3.828 | 4.378 |
| ridge | 2.731 | 3.373 | 3.901 | 4.280 | 4.484 |

Pairs per horizon: 189537, 189273, 188999, 188593, 188130.

## hybrid ST-PIGNN v2 (on LightGBM) vs best baseline (primary)

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM + attention blend | +0.073 | [+0.048, +0.104] | 0.000 | 0/5 | B better |
| 3 h | LightGBM + attention blend | +0.057 | [+0.029, +0.082] | 0.000 | 0/5 | B better |
| 6 h | LightGBM + attention blend | +0.037 | [+0.006, +0.067] | 0.037 | 0/5 | B better |
| 12 h | LightGBM + attention blend | +0.023 | [-0.030, +0.070] | 0.544 | 0/5 | inconclusive |
| 24 h | LightGBM + attention blend | +0.027 | [-0.020, +0.067] | 0.544 | 0/5 | inconclusive |

## ST-PIGNN v2 alone vs best baseline (pre-registered claim)

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM + attention blend | -0.014 | [-0.025, -0.005] | 0.006 | 0/5 | inconclusive |
| 3 h | LightGBM + attention blend | -0.016 | [-0.030, -0.001] | 0.028 | 0/5 | inconclusive |
| 6 h | LightGBM + attention blend | +0.064 | [+0.030, +0.109] | 0.004 | 0/5 | B better |
| 12 h | LightGBM + attention blend | +0.054 | [+0.016, +0.101] | 0.006 | 0/5 | B better |
| 24 h | LightGBM + attention blend | +0.151 | [+0.067, +0.254] | 0.004 | 0/5 | B better |

## hybrid v2 vs hybrid local-only control

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | hybrid v2, local graph only | -0.009 | [-0.013, -0.005] | 0.000 | 2/5 | inconclusive |
| 3 h | hybrid v2, local graph only | +0.003 | [-0.001, +0.007] | 0.309 | 0/5 | inconclusive |
| 6 h | hybrid v2, local graph only | +0.000 | [-0.005, +0.005] | 0.961 | 1/5 | inconclusive |
| 12 h | hybrid v2, local graph only | -0.014 | [-0.044, +0.012] | 0.667 | 0/5 | inconclusive |
| 24 h | hybrid v2, local graph only | +0.010 | [+0.003, +0.018] | 0.020 | 0/5 | B better |

## hybrid v2 vs hybrid attention control

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | hybrid attention (on LightGBM) | -0.001 | [-0.005, +0.003] | 1.000 | 1/5 | inconclusive |
| 3 h | hybrid attention (on LightGBM) | +0.009 | [+0.005, +0.015] | 0.001 | 0/5 | B better |
| 6 h | hybrid attention (on LightGBM) | +0.010 | [+0.003, +0.019] | 0.026 | 0/5 | B better |
| 12 h | hybrid attention (on LightGBM) | +0.009 | [-0.005, +0.025] | 0.656 | 0/5 | inconclusive |
| 24 h | hybrid attention (on LightGBM) | +0.001 | [-0.004, +0.006] | 1.000 | 0/5 | inconclusive |

## hybrid ST-PIGNN v2 (on LightGBM) vs ST-PIGNN v1 + daily lag

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ST-PIGNN v1 + daily lag | -0.173 | [-0.213, -0.142] | 0.000 | 5/5 | A better |
| 3 h | ST-PIGNN v1 + daily lag | -0.184 | [-0.252, -0.136] | 0.000 | 5/5 | A better |
| 6 h | ST-PIGNN v1 + daily lag | -0.189 | [-0.315, -0.104] | 0.000 | 5/5 | A better |
| 12 h | ST-PIGNN v1 + daily lag | -0.185 | [-0.332, -0.074] | 0.002 | 5/5 | A better |
| 24 h | ST-PIGNN v1 + daily lag | -0.127 | [-0.208, -0.059] | 0.002 | 5/5 | A better |

## hybrid ST-PIGNN v2 (on LightGBM) vs attention

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | attention | +0.063 | [+0.036, +0.095] | 0.000 | 0/5 | B better |
| 3 h | attention | +0.021 | [-0.018, +0.051] | 0.725 | 0/5 | inconclusive |
| 6 h | attention | -0.029 | [-0.087, +0.020] | 0.725 | 5/5 | inconclusive |
| 12 h | attention | -0.060 | [-0.140, +0.011] | 0.460 | 5/5 | inconclusive |
| 24 h | attention | -0.041 | [-0.141, +0.052] | 0.725 | 5/5 | inconclusive |

## hybrid ST-PIGNN v2 (on LightGBM) vs LightGBM

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM | -0.022 | [-0.033, -0.013] | 0.000 | 2/5 | inconclusive |
| 3 h | LightGBM | -0.023 | [-0.038, -0.012] | 0.000 | 3/5 | inconclusive |
| 6 h | LightGBM | -0.011 | [-0.024, -0.001] | 0.135 | 1/5 | inconclusive |
| 12 h | LightGBM | -0.033 | [-0.087, +0.014] | 0.443 | 4/5 | inconclusive |
| 24 h | LightGBM | -0.009 | [-0.048, +0.021] | 0.610 | 4/5 | inconclusive |

## hybrid ST-PIGNN v2 (on LightGBM) vs LightGBM + attention blend

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM + attention blend | +0.073 | [+0.048, +0.104] | 0.000 | 0/5 | B better |
| 3 h | LightGBM + attention blend | +0.057 | [+0.029, +0.082] | 0.000 | 0/5 | B better |
| 6 h | LightGBM + attention blend | +0.037 | [+0.006, +0.067] | 0.037 | 0/5 | B better |
| 12 h | LightGBM + attention blend | +0.023 | [-0.030, +0.070] | 0.544 | 0/5 | inconclusive |
| 24 h | LightGBM + attention blend | +0.027 | [-0.020, +0.067] | 0.544 | 0/5 | inconclusive |

## hybrid ST-PIGNN v2 (on LightGBM) vs DCRNN

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | DCRNN | -0.045 | [-0.069, -0.015] | 0.003 | 5/5 | A better |
| 3 h | DCRNN | -0.075 | [-0.112, -0.043] | 0.000 | 5/5 | A better |
| 6 h | DCRNN | -0.113 | [-0.216, -0.045] | 0.003 | 5/5 | A better |
| 12 h | DCRNN | -0.140 | [-0.332, -0.007] | 0.107 | 5/5 | inconclusive |
| 24 h | DCRNN | -0.094 | [-0.191, -0.005] | 0.107 | 5/5 | inconclusive |

## hybrid ST-PIGNN v2 (on LightGBM) vs Graph WaveNet

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | Graph WaveNet | +0.003 | [-0.022, +0.036] | 0.839 | 1/5 | inconclusive |
| 3 h | Graph WaveNet | -0.036 | [-0.077, +0.000] | 0.191 | 5/5 | inconclusive |
| 6 h | Graph WaveNet | -0.087 | [-0.185, -0.018] | 0.117 | 5/5 | inconclusive |
| 12 h | Graph WaveNet | -0.182 | [-0.366, -0.058] | 0.060 | 5/5 | inconclusive |
| 24 h | Graph WaveNet | -0.182 | [-0.303, -0.085] | 0.014 | 5/5 | A better |

## hybrid ST-PIGNN v2 (on LightGBM) vs ridge

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ridge | -0.672 | [-0.913, -0.490] | 0.000 | 5/5 | A better |
| 3 h | ridge | -0.771 | [-1.069, -0.550] | 0.000 | 5/5 | A better |
| 6 h | ridge | -0.786 | [-1.106, -0.549] | 0.000 | 5/5 | A better |
| 12 h | ridge | -0.633 | [-0.904, -0.430] | 0.000 | 5/5 | A better |
| 24 h | ridge | -0.288 | [-0.480, -0.140] | 0.000 | 5/5 | A better |

## v2 alone vs local-only control

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ST-PIGNN v2, local graph only | -0.071 | [-0.086, -0.057] | 0.000 | 5/5 | A better |
| 3 h | ST-PIGNN v2, local graph only | -0.058 | [-0.088, -0.032] | 0.000 | 2/5 | inconclusive |
| 6 h | ST-PIGNN v2, local graph only | +0.024 | [-0.015, +0.064] | 0.314 | 0/5 | inconclusive |
| 12 h | ST-PIGNN v2, local graph only | -0.028 | [-0.083, +0.032] | 0.314 | 0/5 | inconclusive |
| 24 h | ST-PIGNN v2, local graph only | +0.076 | [+0.004, +0.162] | 0.184 | 0/5 | inconclusive |
