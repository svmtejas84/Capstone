# Protocol v4, London: TEST, scored once

MAE in µg/m³, 5-seed ensembles on the station-hours every model scores. A − B < 0 means model A (named in each section) is better. CI: 7-day block bootstrap; p: sign-flip, Holm over the 5 horizons. "A better" needs CI < 0, Holm p < 0.05 and 5/5 seeds of A better than the B ensemble.

## MAE by model

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| hybrid ST-PIGNN v2 (on LightGBM) | 1.961 | 2.470 | 2.865 | 3.277 | 3.693 |
| hybrid v2, local graph only | 1.967 | 2.464 | 2.864 | 3.279 | 3.680 |
| hybrid attention (on LightGBM) | 1.968 | 2.463 | 2.858 | 3.289 | 3.686 |
| ST-PIGNN v2 | 1.896 | 2.427 | 2.879 | 3.435 | 3.808 |
| ST-PIGNN v2, local graph only | 1.962 | 2.452 | 2.847 | 3.378 | 3.742 |
| ST-PIGNN v1 + daily lag | 2.106 | 2.612 | 3.001 | 3.443 | 3.819 |
| attention | 1.914 | 2.439 | 2.943 | 3.399 | 3.814 |
| LightGBM | 1.972 | 2.481 | 2.877 | 3.294 | 3.670 |
| LightGBM + attention blend | 1.902 | 2.414 | 2.856 | 3.289 | 3.668 |
| DCRNN | 2.067 | 2.597 | 3.028 | 3.497 | 3.893 |
| Graph WaveNet | 1.992 | 2.542 | 2.977 | 3.512 | 3.864 |
| ridge | 2.633 | 3.010 | 3.642 | 3.767 | 3.892 |

Pairs per horizon: 121618, 121618, 121618, 121618, 121618.

## hybrid ST-PIGNN v2 (on LightGBM) vs best baseline (primary)

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM + attention blend | +0.058 | [+0.041, +0.079] | 0.000 | 0/5 | B better |
| 3 h | LightGBM + attention blend | +0.055 | [+0.036, +0.076] | 0.000 | 0/5 | B better |
| 6 h | LightGBM + attention blend | +0.009 | [-0.027, +0.036] | 1.000 | 0/5 | inconclusive |
| 12 h | LightGBM + attention blend | -0.012 | [-0.076, +0.046] | 1.000 | 0/5 | inconclusive |
| 24 h | LightGBM + attention blend | +0.024 | [-0.012, +0.052] | 0.229 | 0/5 | inconclusive |

## ST-PIGNN v2 alone vs best baseline (pre-registered claim)

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM + attention blend | -0.007 | [-0.016, +0.002] | 0.448 | 0/5 | inconclusive |
| 3 h | LightGBM + attention blend | +0.013 | [-0.007, +0.035] | 0.448 | 0/5 | inconclusive |
| 6 h | LightGBM + attention blend | +0.023 | [-0.012, +0.054] | 0.448 | 0/5 | inconclusive |
| 12 h | LightGBM + attention blend | +0.147 | [+0.064, +0.221] | 0.000 | 0/5 | B better |
| 24 h | LightGBM + attention blend | +0.140 | [+0.052, +0.243] | 0.007 | 0/5 | B better |

## hybrid v2 vs hybrid local-only control

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | hybrid v2, local graph only | -0.006 | [-0.010, -0.003] | 0.001 | 1/5 | inconclusive |
| 3 h | hybrid v2, local graph only | +0.005 | [-0.000, +0.011] | 0.263 | 0/5 | inconclusive |
| 6 h | hybrid v2, local graph only | +0.001 | [-0.004, +0.007] | 1.000 | 1/5 | inconclusive |
| 12 h | hybrid v2, local graph only | -0.002 | [-0.019, +0.020] | 1.000 | 0/5 | inconclusive |
| 24 h | hybrid v2, local graph only | +0.013 | [+0.006, +0.022] | 0.016 | 1/5 | B better |

## hybrid v2 vs hybrid attention control

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | hybrid attention (on LightGBM) | -0.008 | [-0.012, -0.003] | 0.017 | 1/5 | inconclusive |
| 3 h | hybrid attention (on LightGBM) | +0.007 | [+0.001, +0.012] | 0.105 | 0/5 | inconclusive |
| 6 h | hybrid attention (on LightGBM) | +0.007 | [+0.001, +0.013] | 0.112 | 0/5 | inconclusive |
| 12 h | hybrid attention (on LightGBM) | -0.012 | [-0.030, +0.003] | 0.163 | 0/5 | inconclusive |
| 24 h | hybrid attention (on LightGBM) | +0.007 | [+0.001, +0.014] | 0.112 | 1/5 | inconclusive |

## hybrid ST-PIGNN v2 (on LightGBM) vs ST-PIGNN v1 + daily lag

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ST-PIGNN v1 + daily lag | -0.146 | [-0.176, -0.121] | 0.000 | 5/5 | A better |
| 3 h | ST-PIGNN v1 + daily lag | -0.143 | [-0.178, -0.111] | 0.000 | 5/5 | A better |
| 6 h | ST-PIGNN v1 + daily lag | -0.136 | [-0.197, -0.082] | 0.000 | 5/5 | A better |
| 12 h | ST-PIGNN v1 + daily lag | -0.166 | [-0.269, -0.080] | 0.000 | 5/5 | A better |
| 24 h | ST-PIGNN v1 + daily lag | -0.126 | [-0.241, -0.044] | 0.008 | 5/5 | A better |

## hybrid ST-PIGNN v2 (on LightGBM) vs attention

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | attention | +0.047 | [+0.028, +0.071] | 0.000 | 0/5 | B better |
| 3 h | attention | +0.030 | [-0.001, +0.063] | 0.090 | 0/5 | inconclusive |
| 6 h | attention | -0.078 | [-0.152, -0.026] | 0.017 | 5/5 | A better |
| 12 h | attention | -0.122 | [-0.235, -0.029] | 0.045 | 5/5 | A better |
| 24 h | attention | -0.122 | [-0.231, -0.040] | 0.029 | 5/5 | A better |

## hybrid ST-PIGNN v2 (on LightGBM) vs LightGBM

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM | -0.011 | [-0.017, -0.005] | 0.002 | 1/5 | inconclusive |
| 3 h | LightGBM | -0.012 | [-0.021, -0.001] | 0.051 | 1/5 | inconclusive |
| 6 h | LightGBM | -0.012 | [-0.021, -0.001] | 0.051 | 2/5 | inconclusive |
| 12 h | LightGBM | -0.017 | [-0.046, +0.017] | 0.283 | 1/5 | inconclusive |
| 24 h | LightGBM | +0.023 | [+0.003, +0.042] | 0.042 | 0/5 | B better |

## hybrid ST-PIGNN v2 (on LightGBM) vs LightGBM + attention blend

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM + attention blend | +0.058 | [+0.041, +0.079] | 0.000 | 0/5 | B better |
| 3 h | LightGBM + attention blend | +0.055 | [+0.036, +0.076] | 0.000 | 0/5 | B better |
| 6 h | LightGBM + attention blend | +0.009 | [-0.027, +0.036] | 1.000 | 0/5 | inconclusive |
| 12 h | LightGBM + attention blend | -0.012 | [-0.076, +0.046] | 1.000 | 0/5 | inconclusive |
| 24 h | LightGBM + attention blend | +0.024 | [-0.012, +0.052] | 0.229 | 0/5 | inconclusive |

## hybrid ST-PIGNN v2 (on LightGBM) vs DCRNN

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | DCRNN | -0.106 | [-0.129, -0.087] | 0.000 | 5/5 | A better |
| 3 h | DCRNN | -0.127 | [-0.172, -0.084] | 0.000 | 5/5 | A better |
| 6 h | DCRNN | -0.162 | [-0.254, -0.086] | 0.000 | 5/5 | A better |
| 12 h | DCRNN | -0.220 | [-0.363, -0.086] | 0.001 | 5/5 | A better |
| 24 h | DCRNN | -0.200 | [-0.300, -0.130] | 0.000 | 5/5 | A better |

## hybrid ST-PIGNN v2 (on LightGBM) vs Graph WaveNet

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | Graph WaveNet | -0.031 | [-0.046, -0.016] | 0.002 | 5/5 | A better |
| 3 h | Graph WaveNet | -0.072 | [-0.106, -0.035] | 0.002 | 5/5 | A better |
| 6 h | Graph WaveNet | -0.111 | [-0.178, -0.051] | 0.002 | 5/5 | A better |
| 12 h | Graph WaveNet | -0.235 | [-0.366, -0.106] | 0.001 | 5/5 | A better |
| 24 h | Graph WaveNet | -0.171 | [-0.296, -0.081] | 0.005 | 5/5 | A better |

## hybrid ST-PIGNN v2 (on LightGBM) vs ridge

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ridge | -0.673 | [-0.919, -0.481] | 0.000 | 5/5 | A better |
| 3 h | ridge | -0.541 | [-0.696, -0.408] | 0.000 | 5/5 | A better |
| 6 h | ridge | -0.776 | [-0.946, -0.623] | 0.000 | 5/5 | A better |
| 12 h | ridge | -0.490 | [-0.663, -0.325] | 0.000 | 5/5 | A better |
| 24 h | ridge | -0.199 | [-0.320, -0.082] | 0.000 | 5/5 | A better |

## v2 alone vs local-only control

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ST-PIGNN v2, local graph only | -0.066 | [-0.080, -0.054] | 0.000 | 5/5 | A better |
| 3 h | ST-PIGNN v2, local graph only | -0.025 | [-0.047, +0.001] | 0.182 | 0/5 | inconclusive |
| 6 h | ST-PIGNN v2, local graph only | +0.032 | [-0.009, +0.076] | 0.273 | 0/5 | inconclusive |
| 12 h | ST-PIGNN v2, local graph only | +0.057 | [-0.034, +0.138] | 0.273 | 0/5 | inconclusive |
| 24 h | ST-PIGNN v2, local graph only | +0.067 | [+0.005, +0.137] | 0.182 | 0/5 | inconclusive |

## ST-PIGNN v2 alone vs ST-PIGNN v1 + daily lag

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ST-PIGNN v1 + daily lag | -0.211 | [-0.258, -0.174] | 0.000 | 5/5 | A better |
| 3 h | ST-PIGNN v1 + daily lag | -0.185 | [-0.229, -0.151] | 0.000 | 5/5 | A better |
| 6 h | ST-PIGNN v1 + daily lag | -0.122 | [-0.175, -0.079] | 0.000 | 5/5 | A better |
| 12 h | ST-PIGNN v1 + daily lag | -0.008 | [-0.078, +0.045] | 1.000 | 1/5 | inconclusive |
| 24 h | ST-PIGNN v1 + daily lag | -0.011 | [-0.084, +0.056] | 1.000 | 0/5 | inconclusive |

## ST-PIGNN v2 alone vs attention

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | attention | -0.018 | [-0.026, -0.009] | 0.001 | 0/5 | inconclusive |
| 3 h | attention | -0.012 | [-0.037, +0.016] | 0.783 | 0/5 | inconclusive |
| 6 h | attention | -0.064 | [-0.100, -0.036] | 0.003 | 2/5 | inconclusive |
| 12 h | attention | +0.036 | [-0.025, +0.082] | 0.566 | 0/5 | inconclusive |
| 24 h | attention | -0.006 | [-0.068, +0.051] | 0.830 | 0/5 | inconclusive |

## ST-PIGNN v2 alone vs LightGBM

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM | -0.076 | [-0.106, -0.053] | 0.000 | 5/5 | A better |
| 3 h | LightGBM | -0.054 | [-0.084, -0.026] | 0.001 | 2/5 | inconclusive |
| 6 h | LightGBM | +0.002 | [-0.049, +0.062] | 0.931 | 0/5 | inconclusive |
| 12 h | LightGBM | +0.141 | [+0.028, +0.254] | 0.040 | 0/5 | B better |
| 24 h | LightGBM | +0.139 | [+0.035, +0.267] | 0.040 | 0/5 | B better |

## ST-PIGNN v2 alone vs LightGBM + attention blend

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM + attention blend | -0.007 | [-0.016, +0.002] | 0.448 | 0/5 | inconclusive |
| 3 h | LightGBM + attention blend | +0.013 | [-0.007, +0.035] | 0.448 | 0/5 | inconclusive |
| 6 h | LightGBM + attention blend | +0.023 | [-0.012, +0.054] | 0.448 | 0/5 | inconclusive |
| 12 h | LightGBM + attention blend | +0.147 | [+0.064, +0.221] | 0.000 | 0/5 | B better |
| 24 h | LightGBM + attention blend | +0.140 | [+0.052, +0.243] | 0.007 | 0/5 | B better |

## ST-PIGNN v2 alone vs DCRNN

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | DCRNN | -0.171 | [-0.207, -0.143] | 0.000 | 5/5 | A better |
| 3 h | DCRNN | -0.169 | [-0.224, -0.121] | 0.000 | 5/5 | A better |
| 6 h | DCRNN | -0.148 | [-0.211, -0.095] | 0.000 | 5/5 | A better |
| 12 h | DCRNN | -0.062 | [-0.149, +0.025] | 0.191 | 3/5 | inconclusive |
| 24 h | DCRNN | -0.085 | [-0.184, +0.001] | 0.131 | 4/5 | inconclusive |

## ST-PIGNN v2 alone vs Graph WaveNet

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | Graph WaveNet | -0.096 | [-0.120, -0.075] | 0.000 | 5/5 | A better |
| 3 h | Graph WaveNet | -0.115 | [-0.157, -0.072] | 0.000 | 5/5 | A better |
| 6 h | Graph WaveNet | -0.097 | [-0.150, -0.047] | 0.001 | 4/5 | inconclusive |
| 12 h | Graph WaveNet | -0.076 | [-0.155, +0.004] | 0.142 | 3/5 | inconclusive |
| 24 h | Graph WaveNet | -0.056 | [-0.140, +0.021] | 0.215 | 2/5 | inconclusive |

## ST-PIGNN v2 alone vs ridge

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ridge | -0.738 | [-0.992, -0.538] | 0.000 | 5/5 | A better |
| 3 h | ridge | -0.583 | [-0.747, -0.447] | 0.000 | 5/5 | A better |
| 6 h | ridge | -0.763 | [-0.918, -0.619] | 0.000 | 5/5 | A better |
| 12 h | ridge | -0.331 | [-0.433, -0.219] | 0.000 | 5/5 | A better |
| 24 h | ridge | -0.083 | [-0.183, +0.048] | 0.174 | 4/5 | inconclusive |
