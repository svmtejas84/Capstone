# Protocol v4, Bengaluru: TEST, scored once

MAE in µg/m³, 5-seed ensembles on the station-hours every model scores. A − B < 0 means model A (named in each section) is better. CI: 7-day block bootstrap; p: sign-flip, Holm over the 5 horizons. "A better" needs CI < 0, Holm p < 0.05 and 5/5 seeds of A better than the B ensemble.

## MAE by model

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| hybrid ST-PIGNN v2 (on LightGBM) | 6.175 | 7.454 | 8.210 | 8.887 | 9.552 |
| hybrid v2, local graph only | 6.176 | 7.455 | 8.214 | 8.894 | 9.558 |
| hybrid attention (on LightGBM) | 6.176 | 7.455 | 8.212 | 8.894 | 9.551 |
| ST-PIGNN v2 | 8.311 | 9.282 | 10.696 | 11.480 | 11.995 |
| ST-PIGNN v2, local graph only | 8.357 | 9.671 | 10.649 | 11.534 | 11.582 |
| ST-PIGNN v1 + daily lag | 6.653 | 8.235 | 9.193 | 9.752 | 9.491 |
| attention | 7.321 | 9.097 | 10.792 | 10.944 | 12.105 |
| LightGBM | 6.174 | 7.454 | 8.215 | 8.890 | 9.568 |
| LightGBM + attention blend | 6.174 | 7.454 | 8.215 | 8.890 | 9.652 |
| DCRNN | 7.063 | 9.286 | 10.234 | 10.979 | 10.145 |
| Graph WaveNet | 6.967 | 9.298 | 10.264 | 11.510 | 11.611 |
| ridge | 7.127 | 9.011 | 10.028 | 10.131 | 9.564 |

Pairs per horizon: 42901, 42901, 42901, 42901, 42901.

## hybrid ST-PIGNN v2 (on LightGBM) vs best baseline (primary)

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM | +0.001 | [-0.002, +0.004] | 1.000 | 2/5 | inconclusive |
| 3 h | LightGBM | +0.000 | [-0.009, +0.007] | 1.000 | 2/5 | inconclusive |
| 6 h | LightGBM | -0.005 | [-0.014, +0.003] | 1.000 | 5/5 | inconclusive |
| 12 h | LightGBM | -0.003 | [-0.032, +0.025] | 1.000 | 2/5 | inconclusive |
| 24 h | LightGBM + attention blend | -0.100 | [-0.165, -0.050] | 0.010 | 5/5 | A better |

## ST-PIGNN v2 alone vs best baseline (pre-registered claim)

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM | +2.137 | [+1.808, +2.404] | 0.000 | 0/5 | B better |
| 3 h | LightGBM | +1.828 | [+1.496, +2.103] | 0.000 | 0/5 | B better |
| 6 h | LightGBM | +2.481 | [+2.007, +2.852] | 0.000 | 0/5 | B better |
| 12 h | LightGBM | +2.590 | [+2.026, +3.048] | 0.000 | 0/5 | B better |
| 24 h | LightGBM + attention blend | +2.343 | [+1.801, +2.842] | 0.000 | 0/5 | B better |

## hybrid v2 vs hybrid local-only control

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | hybrid v2, local graph only | -0.001 | [-0.002, -0.001] | 0.001 | 3/5 | inconclusive |
| 3 h | hybrid v2, local graph only | -0.001 | [-0.004, +0.001] | 0.400 | 2/5 | inconclusive |
| 6 h | hybrid v2, local graph only | -0.004 | [-0.006, -0.002] | 0.001 | 5/5 | A better |
| 12 h | hybrid v2, local graph only | -0.006 | [-0.015, +0.002] | 0.374 | 2/5 | inconclusive |
| 24 h | hybrid v2, local graph only | -0.006 | [-0.014, +0.001] | 0.374 | 3/5 | inconclusive |

## hybrid v2 vs hybrid attention control

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | hybrid attention (on LightGBM) | -0.001 | [-0.002, -0.000] | 0.009 | 3/5 | inconclusive |
| 3 h | hybrid attention (on LightGBM) | -0.001 | [-0.002, -0.001] | 0.009 | 2/5 | inconclusive |
| 6 h | hybrid attention (on LightGBM) | -0.003 | [-0.003, -0.002] | 0.000 | 5/5 | A better |
| 12 h | hybrid attention (on LightGBM) | -0.007 | [-0.010, -0.003] | 0.002 | 2/5 | inconclusive |
| 24 h | hybrid attention (on LightGBM) | +0.001 | [-0.001, +0.003] | 0.427 | 1/5 | inconclusive |

## hybrid ST-PIGNN v2 (on LightGBM) vs ST-PIGNN v1 + daily lag

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ST-PIGNN v1 + daily lag | -0.478 | [-0.569, -0.347] | 0.000 | 5/5 | A better |
| 3 h | ST-PIGNN v1 + daily lag | -0.781 | [-0.933, -0.599] | 0.000 | 5/5 | A better |
| 6 h | ST-PIGNN v1 + daily lag | -0.983 | [-1.233, -0.737] | 0.000 | 5/5 | A better |
| 12 h | ST-PIGNN v1 + daily lag | -0.864 | [-1.244, -0.551] | 0.000 | 5/5 | A better |
| 24 h | ST-PIGNN v1 + daily lag | +0.061 | [-0.150, +0.346] | 0.666 | 0/5 | inconclusive |

## hybrid ST-PIGNN v2 (on LightGBM) vs attention

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | attention | -1.146 | [-1.272, -0.955] | 0.000 | 5/5 | A better |
| 3 h | attention | -1.643 | [-1.831, -1.374] | 0.000 | 5/5 | A better |
| 6 h | attention | -2.582 | [-2.788, -2.337] | 0.000 | 5/5 | A better |
| 12 h | attention | -2.057 | [-2.305, -1.707] | 0.000 | 5/5 | A better |
| 24 h | attention | -2.553 | [-3.166, -2.074] | 0.000 | 5/5 | A better |

## hybrid ST-PIGNN v2 (on LightGBM) vs LightGBM

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM | +0.001 | [-0.002, +0.004] | 1.000 | 2/5 | inconclusive |
| 3 h | LightGBM | +0.000 | [-0.009, +0.007] | 1.000 | 2/5 | inconclusive |
| 6 h | LightGBM | -0.005 | [-0.014, +0.003] | 1.000 | 5/5 | inconclusive |
| 12 h | LightGBM | -0.003 | [-0.032, +0.025] | 1.000 | 2/5 | inconclusive |
| 24 h | LightGBM | -0.016 | [-0.039, +0.004] | 0.778 | 5/5 | inconclusive |

## hybrid ST-PIGNN v2 (on LightGBM) vs LightGBM + attention blend

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM + attention blend | +0.001 | [-0.002, +0.004] | 1.000 | 2/5 | inconclusive |
| 3 h | LightGBM + attention blend | +0.000 | [-0.009, +0.007] | 1.000 | 2/5 | inconclusive |
| 6 h | LightGBM + attention blend | -0.005 | [-0.014, +0.003] | 1.000 | 5/5 | inconclusive |
| 12 h | LightGBM + attention blend | -0.003 | [-0.032, +0.025] | 1.000 | 2/5 | inconclusive |
| 24 h | LightGBM + attention blend | -0.100 | [-0.165, -0.050] | 0.010 | 5/5 | A better |

## hybrid ST-PIGNN v2 (on LightGBM) vs DCRNN

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | DCRNN | -0.888 | [-1.002, -0.728] | 0.000 | 5/5 | A better |
| 3 h | DCRNN | -1.832 | [-2.056, -1.531] | 0.000 | 5/5 | A better |
| 6 h | DCRNN | -2.024 | [-2.354, -1.582] | 0.000 | 5/5 | A better |
| 12 h | DCRNN | -2.092 | [-2.432, -1.614] | 0.000 | 5/5 | A better |
| 24 h | DCRNN | -0.593 | [-0.849, -0.381] | 0.000 | 5/5 | A better |

## hybrid ST-PIGNN v2 (on LightGBM) vs Graph WaveNet

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | Graph WaveNet | -0.792 | [-0.910, -0.630] | 0.000 | 5/5 | A better |
| 3 h | Graph WaveNet | -1.844 | [-2.213, -1.393] | 0.000 | 5/5 | A better |
| 6 h | Graph WaveNet | -2.054 | [-2.419, -1.603] | 0.000 | 5/5 | A better |
| 12 h | Graph WaveNet | -2.623 | [-3.144, -1.983] | 0.000 | 5/5 | A better |
| 24 h | Graph WaveNet | -2.059 | [-2.657, -1.431] | 0.000 | 5/5 | A better |

## hybrid ST-PIGNN v2 (on LightGBM) vs ridge

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ridge | -0.952 | [-1.113, -0.712] | 0.000 | 5/5 | A better |
| 3 h | ridge | -1.557 | [-1.855, -1.126] | 0.000 | 5/5 | A better |
| 6 h | ridge | -1.819 | [-2.185, -1.307] | 0.000 | 5/5 | A better |
| 12 h | ridge | -1.243 | [-1.548, -0.812] | 0.000 | 5/5 | A better |
| 24 h | ridge | -0.012 | [-0.406, +0.507] | 0.962 | 4/5 | inconclusive |

## v2 alone vs local-only control

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ST-PIGNN v2, local graph only | -0.046 | [-0.138, +0.036] | 0.907 | 2/5 | inconclusive |
| 3 h | ST-PIGNN v2, local graph only | -0.388 | [-0.505, -0.276] | 0.000 | 1/5 | inconclusive |
| 6 h | ST-PIGNN v2, local graph only | +0.047 | [-0.064, +0.137] | 0.907 | 0/5 | inconclusive |
| 12 h | ST-PIGNN v2, local graph only | -0.054 | [-0.176, +0.051] | 0.907 | 0/5 | inconclusive |
| 24 h | ST-PIGNN v2, local graph only | +0.413 | [+0.276, +0.576] | 0.000 | 0/5 | B better |

## ST-PIGNN v2 alone vs ST-PIGNN v1 + daily lag

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ST-PIGNN v1 + daily lag | +1.658 | [+1.391, +1.903] | 0.000 | 0/5 | B better |
| 3 h | ST-PIGNN v1 + daily lag | +1.047 | [+0.763, +1.301] | 0.000 | 0/5 | B better |
| 6 h | ST-PIGNN v1 + daily lag | +1.502 | [+1.039, +1.862] | 0.000 | 0/5 | B better |
| 12 h | ST-PIGNN v1 + daily lag | +1.728 | [+1.104, +2.200] | 0.000 | 0/5 | B better |
| 24 h | ST-PIGNN v1 + daily lag | +2.504 | [+1.994, +3.033] | 0.000 | 0/5 | B better |

## ST-PIGNN v2 alone vs attention

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | attention | +0.991 | [+0.735, +1.229] | 0.000 | 0/5 | B better |
| 3 h | attention | +0.186 | [+0.021, +0.362] | 0.130 | 0/5 | inconclusive |
| 6 h | attention | -0.096 | [-0.555, +0.253] | 1.000 | 0/5 | inconclusive |
| 12 h | attention | +0.536 | [+0.139, +0.923] | 0.042 | 0/5 | B better |
| 24 h | attention | -0.110 | [-0.983, +0.638] | 1.000 | 1/5 | inconclusive |

## ST-PIGNN v2 alone vs LightGBM

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM | +2.137 | [+1.808, +2.404] | 0.000 | 0/5 | B better |
| 3 h | LightGBM | +1.828 | [+1.496, +2.103] | 0.000 | 0/5 | B better |
| 6 h | LightGBM | +2.481 | [+2.007, +2.852] | 0.000 | 0/5 | B better |
| 12 h | LightGBM | +2.590 | [+2.026, +3.048] | 0.000 | 0/5 | B better |
| 24 h | LightGBM | +2.427 | [+1.908, +2.924] | 0.000 | 0/5 | B better |

## ST-PIGNN v2 alone vs LightGBM + attention blend

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM + attention blend | +2.137 | [+1.808, +2.404] | 0.000 | 0/5 | B better |
| 3 h | LightGBM + attention blend | +1.828 | [+1.496, +2.103] | 0.000 | 0/5 | B better |
| 6 h | LightGBM + attention blend | +2.481 | [+2.007, +2.852] | 0.000 | 0/5 | B better |
| 12 h | LightGBM + attention blend | +2.590 | [+2.026, +3.048] | 0.000 | 0/5 | B better |
| 24 h | LightGBM + attention blend | +2.343 | [+1.801, +2.842] | 0.000 | 0/5 | B better |

## ST-PIGNN v2 alone vs DCRNN

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | DCRNN | +1.248 | [+0.979, +1.504] | 0.000 | 0/5 | B better |
| 3 h | DCRNN | -0.004 | [-0.205, +0.227] | 0.974 | 0/5 | inconclusive |
| 6 h | DCRNN | +0.461 | [+0.296, +0.694] | 0.000 | 0/5 | B better |
| 12 h | DCRNN | +0.501 | [+0.214, +0.840] | 0.011 | 0/5 | B better |
| 24 h | DCRNN | +1.850 | [+1.470, +2.174] | 0.000 | 0/5 | B better |

## ST-PIGNN v2 alone vs Graph WaveNet

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | Graph WaveNet | +1.344 | [+1.117, +1.574] | 0.000 | 0/5 | B better |
| 3 h | Graph WaveNet | -0.016 | [-0.269, +0.235] | 1.000 | 0/5 | inconclusive |
| 6 h | Graph WaveNet | +0.431 | [+0.181, +0.699] | 0.006 | 0/5 | B better |
| 12 h | Graph WaveNet | -0.030 | [-0.380, +0.352] | 1.000 | 0/5 | inconclusive |
| 24 h | Graph WaveNet | +0.384 | [-0.076, +0.882] | 0.256 | 0/5 | inconclusive |

## ST-PIGNN v2 alone vs ridge

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ridge | +1.184 | [+0.938, +1.449] | 0.000 | 0/5 | B better |
| 3 h | ridge | +0.271 | [+0.085, +0.528] | 0.034 | 0/5 | B better |
| 6 h | ridge | +0.667 | [+0.404, +1.002] | 0.000 | 0/5 | B better |
| 12 h | ridge | +1.349 | [+0.945, +1.757] | 0.000 | 0/5 | B better |
| 24 h | ridge | +2.431 | [+1.894, +3.057] | 0.000 | 0/5 | B better |
