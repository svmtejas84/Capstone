# Protocol v4, London: validation (selection data)

MAE in µg/m³, 5-seed ensembles on the station-hours every model scores. A − B < 0 means ST-PIGNN v2 is better. CI: 7-day block bootstrap; p: sign-flip, Holm over the 5 horizons. "A better" needs CI < 0, Holm p < 0.05 and 5/5 v2 seeds better than the baseline ensemble.

## MAE by model

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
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

## v2 vs best baseline (primary)

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM + attention blend | -0.014 | [-0.025, -0.005] | 0.006 | 0/5 | inconclusive |
| 3 h | LightGBM + attention blend | -0.016 | [-0.030, -0.001] | 0.028 | 0/5 | inconclusive |
| 6 h | LightGBM + attention blend | +0.064 | [+0.030, +0.109] | 0.004 | 0/5 | B better |
| 12 h | LightGBM + attention blend | +0.054 | [+0.016, +0.101] | 0.006 | 0/5 | B better |
| 24 h | LightGBM + attention blend | +0.151 | [+0.067, +0.254] | 0.004 | 0/5 | B better |

## v2 vs ST-PIGNN v1 + daily lag

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ST-PIGNN v1 + daily lag | -0.260 | [-0.323, -0.210] | 0.000 | 5/5 | A better |
| 3 h | ST-PIGNN v1 + daily lag | -0.257 | [-0.340, -0.190] | 0.000 | 5/5 | A better |
| 6 h | ST-PIGNN v1 + daily lag | -0.162 | [-0.248, -0.086] | 0.000 | 5/5 | A better |
| 12 h | ST-PIGNN v1 + daily lag | -0.154 | [-0.276, -0.054] | 0.002 | 5/5 | A better |
| 24 h | ST-PIGNN v1 + daily lag | -0.003 | [-0.095, +0.112] | 0.959 | 1/5 | inconclusive |

## v2 vs attention

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | attention | -0.024 | [-0.034, -0.016] | 0.000 | 0/5 | inconclusive |
| 3 h | attention | -0.053 | [-0.068, -0.039] | 0.000 | 2/5 | inconclusive |
| 6 h | attention | -0.002 | [-0.029, +0.032] | 0.902 | 0/5 | inconclusive |
| 12 h | attention | -0.029 | [-0.063, +0.016] | 0.230 | 0/5 | inconclusive |
| 24 h | attention | +0.083 | [+0.011, +0.172] | 0.082 | 0/5 | inconclusive |

## v2 vs LightGBM

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM | -0.109 | [-0.152, -0.074] | 0.000 | 5/5 | A better |
| 3 h | LightGBM | -0.096 | [-0.135, -0.054] | 0.000 | 4/5 | inconclusive |
| 6 h | LightGBM | +0.016 | [-0.029, +0.077] | 1.000 | 0/5 | inconclusive |
| 12 h | LightGBM | -0.002 | [-0.074, +0.072] | 1.000 | 0/5 | inconclusive |
| 24 h | LightGBM | +0.115 | [+0.007, +0.240] | 0.146 | 0/5 | inconclusive |

## v2 vs LightGBM + attention blend

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | LightGBM + attention blend | -0.014 | [-0.025, -0.005] | 0.006 | 0/5 | inconclusive |
| 3 h | LightGBM + attention blend | -0.016 | [-0.030, -0.001] | 0.028 | 0/5 | inconclusive |
| 6 h | LightGBM + attention blend | +0.064 | [+0.030, +0.109] | 0.004 | 0/5 | B better |
| 12 h | LightGBM + attention blend | +0.054 | [+0.016, +0.101] | 0.006 | 0/5 | B better |
| 24 h | LightGBM + attention blend | +0.151 | [+0.067, +0.254] | 0.004 | 0/5 | B better |

## v2 vs DCRNN

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | DCRNN | -0.132 | [-0.155, -0.111] | 0.000 | 5/5 | A better |
| 3 h | DCRNN | -0.149 | [-0.188, -0.114] | 0.000 | 5/5 | A better |
| 6 h | DCRNN | -0.086 | [-0.161, -0.014] | 0.064 | 2/5 | inconclusive |
| 12 h | DCRNN | -0.109 | [-0.280, +0.024] | 0.363 | 4/5 | inconclusive |
| 24 h | DCRNN | +0.030 | [-0.094, +0.185] | 0.657 | 0/5 | inconclusive |

## v2 vs Graph WaveNet

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | Graph WaveNet | -0.084 | [-0.103, -0.067] | 0.000 | 5/5 | A better |
| 3 h | Graph WaveNet | -0.110 | [-0.142, -0.078] | 0.000 | 5/5 | A better |
| 6 h | Graph WaveNet | -0.060 | [-0.124, +0.003] | 0.173 | 1/5 | inconclusive |
| 12 h | Graph WaveNet | -0.151 | [-0.309, -0.029] | 0.106 | 5/5 | inconclusive |
| 24 h | Graph WaveNet | -0.058 | [-0.159, +0.059] | 0.326 | 2/5 | inconclusive |

## v2 vs ridge

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ridge | -0.759 | [-1.022, -0.559] | 0.000 | 5/5 | A better |
| 3 h | ridge | -0.845 | [-1.157, -0.599] | 0.000 | 5/5 | A better |
| 6 h | ridge | -0.759 | [-1.053, -0.534] | 0.000 | 5/5 | A better |
| 12 h | ridge | -0.602 | [-0.857, -0.411] | 0.000 | 5/5 | A better |
| 24 h | ridge | -0.164 | [-0.329, -0.004] | 0.048 | 5/5 | A better |

## v2 vs local-only control

| Horizon | Baseline | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|---|
| 1 h | ST-PIGNN v2, local graph only | -0.071 | [-0.086, -0.057] | 0.000 | 5/5 | A better |
| 3 h | ST-PIGNN v2, local graph only | -0.058 | [-0.088, -0.032] | 0.000 | 2/5 | inconclusive |
| 6 h | ST-PIGNN v2, local graph only | +0.024 | [-0.015, +0.064] | 0.314 | 0/5 | inconclusive |
| 12 h | ST-PIGNN v2, local graph only | -0.028 | [-0.083, +0.032] | 0.314 | 0/5 | inconclusive |
| 24 h | ST-PIGNN v2, local graph only | +0.076 | [+0.004, +0.162] | 0.184 | 0/5 | inconclusive |
