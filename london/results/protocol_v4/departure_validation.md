# London: departure-from-normal model, validation

MAE (µg/m³), 5-seed ensembles, 188130 common pairs at 24 h. Settings chosen on validation: {"1": {"dim": 64, "lr": 0.001, "validation_mae": 2.0909931587043364}, "12": {"dim": 64, "lr": 0.001, "validation_mae": 3.74871000392035}, "24": {"dim": 32, "lr": 0.001, "validation_mae": 4.3219542376969935}, "3": {"dim": 64, "lr": 0.001, "validation_mae": 2.6432722135641784}, "6": {"dim": 64, "lr": 0.001, "validation_mae": 3.1939566380515334}}.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| departure model (full) | 2.065 | 2.612 | 3.163 | 3.720 | 4.300 |
| departure model, no graph | 2.066 | 2.615 | 3.166 | 3.726 | 4.301 |
| departure model, shuffled wind | 2.064 | 2.613 | 3.162 | 3.722 | 4.299 |
| LightGBM + departure features | 2.070 | 2.615 | 3.122 | 3.679 | 4.181 |
| ST-PIGNN v2 | 1.971 | 2.528 | 3.142 | 3.677 | 4.319 |
| hybrid ST-PIGNN v2 (on LightGBM) | 2.058 | 2.601 | 3.115 | 3.647 | 4.195 |
| LightGBM | 2.080 | 2.624 | 3.126 | 3.679 | 4.204 |
| ST-PIGNN v1 + daily lag | 2.231 | 2.785 | 3.304 | 3.832 | 4.322 |
| attention | 1.995 | 2.581 | 3.144 | 3.706 | 4.236 |
| DCRNN | 2.103 | 2.676 | 3.228 | 3.787 | 4.289 |
| Graph WaveNet | 2.055 | 2.637 | 3.201 | 3.828 | 4.378 |
| LightGBM + attention blend | 1.985 | 2.544 | 3.078 | 3.624 | 4.169 |
| ridge | 2.731 | 3.373 | 3.901 | 4.280 | 4.484 |

## departure model vs departure model, no graph

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.000 | [-0.004, +0.004] | 1.000 | 0/5 | inconclusive |
| 3 h | -0.003 | [-0.009, +0.002] | 0.851 | 0/5 | inconclusive |
| 6 h | -0.003 | [-0.010, +0.004] | 1.000 | 0/5 | inconclusive |
| 12 h | -0.006 | [-0.012, +0.000] | 0.190 | 0/5 | inconclusive |
| 24 h | -0.001 | [-0.027, +0.023] | 1.000 | 0/5 | inconclusive |

## departure model vs departure model, shuffled wind

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.001 | [-0.001, +0.003] | 1.000 | 0/5 | inconclusive |
| 3 h | -0.001 | [-0.003, +0.002] | 1.000 | 0/5 | inconclusive |
| 6 h | +0.001 | [-0.002, +0.004] | 1.000 | 0/5 | inconclusive |
| 12 h | -0.002 | [-0.005, +0.001] | 1.000 | 0/5 | inconclusive |
| 24 h | +0.002 | [-0.019, +0.023] | 1.000 | 0/5 | inconclusive |

## departure model vs LightGBM + departure features

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.005 | [-0.038, +0.021] | 1.000 | 1/5 | inconclusive |
| 3 h | -0.003 | [-0.034, +0.028] | 1.000 | 0/5 | inconclusive |
| 6 h | +0.041 | [-0.013, +0.112] | 0.894 | 0/5 | inconclusive |
| 12 h | +0.041 | [-0.051, +0.147] | 1.000 | 0/5 | inconclusive |
| 24 h | +0.119 | [+0.029, +0.239] | 0.122 | 0/5 | inconclusive |

## departure model vs LightGBM

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.015 | [-0.052, +0.013] | 1.000 | 3/5 | inconclusive |
| 3 h | -0.012 | [-0.040, +0.019] | 1.000 | 1/5 | inconclusive |
| 6 h | +0.037 | [-0.010, +0.099] | 0.802 | 0/5 | inconclusive |
| 12 h | +0.041 | [-0.047, +0.138] | 1.000 | 0/5 | inconclusive |
| 24 h | +0.096 | [-0.001, +0.212] | 0.498 | 0/5 | inconclusive |

## departure model vs LightGBM + attention blend

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.080 | [+0.063, +0.099] | 0.000 | 0/5 | B better |
| 3 h | +0.068 | [+0.041, +0.097] | 0.000 | 0/5 | B better |
| 6 h | +0.085 | [+0.046, +0.134] | 0.000 | 0/5 | B better |
| 12 h | +0.096 | [+0.018, +0.187] | 0.037 | 0/5 | B better |
| 24 h | +0.132 | [+0.044, +0.242] | 0.022 | 0/5 | B better |

## departure model vs ST-PIGNN v2

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.094 | [+0.077, +0.113] | 0.000 | 0/5 | B better |
| 3 h | +0.084 | [+0.053, +0.117] | 0.000 | 0/5 | B better |
| 6 h | +0.021 | [-0.021, +0.060] | 0.695 | 0/5 | inconclusive |
| 12 h | +0.043 | [-0.034, +0.127] | 0.695 | 0/5 | inconclusive |
| 24 h | -0.019 | [-0.122, +0.068] | 0.729 | 2/5 | inconclusive |

## departure model vs hybrid ST-PIGNN v2 (on LightGBM)

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.007 | [-0.022, +0.030] | 1.000 | 0/5 | inconclusive |
| 3 h | +0.010 | [-0.013, +0.040] | 1.000 | 0/5 | inconclusive |
| 6 h | +0.048 | [-0.001, +0.116] | 0.504 | 0/5 | inconclusive |
| 12 h | +0.074 | [-0.024, +0.191] | 0.619 | 0/5 | inconclusive |
| 24 h | +0.105 | [+0.011, +0.229] | 0.343 | 0/5 | inconclusive |

## departure model vs ST-PIGNN v1 + daily lag

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.166 | [-0.220, -0.125] | 0.000 | 5/5 | A better |
| 3 h | -0.173 | [-0.240, -0.126] | 0.000 | 5/5 | A better |
| 6 h | -0.141 | [-0.217, -0.083] | 0.000 | 5/5 | A better |
| 12 h | -0.112 | [-0.199, -0.038] | 0.030 | 5/5 | A better |
| 24 h | -0.022 | [-0.131, +0.102] | 0.723 | 4/5 | inconclusive |

## departure model vs attention

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.070 | [+0.051, +0.090] | 0.000 | 0/5 | B better |
| 3 h | +0.031 | [-0.002, +0.066] | 0.246 | 0/5 | inconclusive |
| 6 h | +0.019 | [-0.023, +0.065] | 0.748 | 0/5 | inconclusive |
| 12 h | +0.014 | [-0.078, +0.112] | 0.766 | 0/5 | inconclusive |
| 24 h | +0.064 | [-0.038, +0.174] | 0.748 | 0/5 | inconclusive |

## departure model vs DCRNN

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.038 | [-0.052, -0.023] | 0.000 | 5/5 | A better |
| 3 h | -0.065 | [-0.094, -0.036] | 0.001 | 5/5 | A better |
| 6 h | -0.065 | [-0.130, -0.003] | 0.280 | 5/5 | inconclusive |
| 12 h | -0.067 | [-0.198, +0.050] | 0.765 | 3/5 | inconclusive |
| 24 h | +0.011 | [-0.104, +0.151] | 0.865 | 0/5 | inconclusive |

## departure model vs Graph WaveNet

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.010 | [-0.006, +0.026] | 0.726 | 0/5 | inconclusive |
| 3 h | -0.025 | [-0.058, +0.009] | 0.726 | 1/5 | inconclusive |
| 6 h | -0.039 | [-0.102, +0.022] | 0.726 | 3/5 | inconclusive |
| 12 h | -0.108 | [-0.237, -0.001] | 0.701 | 5/5 | inconclusive |
| 24 h | -0.077 | [-0.214, +0.061] | 0.726 | 5/5 | inconclusive |

## departure model vs ridge

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.665 | [-0.913, -0.474] | 0.000 | 5/5 | A better |
| 3 h | -0.761 | [-1.059, -0.536] | 0.000 | 5/5 | A better |
| 6 h | -0.738 | [-1.021, -0.525] | 0.000 | 5/5 | A better |
| 12 h | -0.560 | [-0.794, -0.377] | 0.000 | 5/5 | A better |
| 24 h | -0.183 | [-0.329, -0.061] | 0.010 | 5/5 | A better |
