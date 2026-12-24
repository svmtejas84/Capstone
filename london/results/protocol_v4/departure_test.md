# London: departure-from-normal model, test (post-hoc: 2026 was already scored once)

MAE (µg/m³), 5-seed ensembles, 121618 common pairs at 24 h. Settings chosen on validation: {"1": {"dim": 64, "lr": 0.001, "validation_mae": 2.0909931587043364}, "12": {"dim": 64, "lr": 0.001, "validation_mae": 3.74871000392035}, "24": {"dim": 32, "lr": 0.001, "validation_mae": 4.3219542376969935}, "3": {"dim": 64, "lr": 0.001, "validation_mae": 2.6432722135641784}, "6": {"dim": 64, "lr": 0.001, "validation_mae": 3.1939566380515334}}.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| departure model (full) | 1.959 | 2.459 | 2.870 | 3.358 | 3.713 |
| departure model, no graph | 1.961 | 2.466 | 2.878 | 3.360 | 3.728 |
| departure model, shuffled wind | 1.960 | 2.461 | 2.871 | 3.359 | 3.719 |
| LightGBM + departure features | 1.958 | 2.462 | 2.856 | 3.267 | 3.647 |
| ST-PIGNN v2 | 1.896 | 2.427 | 2.879 | 3.435 | 3.808 |
| hybrid ST-PIGNN v2 (on LightGBM) | 1.961 | 2.470 | 2.865 | 3.277 | 3.693 |
| LightGBM | 1.972 | 2.481 | 2.877 | 3.294 | 3.670 |
| ST-PIGNN v1 + daily lag | 2.106 | 2.612 | 3.001 | 3.443 | 3.819 |
| attention | 1.914 | 2.439 | 2.943 | 3.399 | 3.814 |
| DCRNN | 2.067 | 2.597 | 3.028 | 3.497 | 3.893 |
| Graph WaveNet | 1.992 | 2.542 | 2.977 | 3.512 | 3.864 |
| LightGBM + attention blend | 1.902 | 2.414 | 2.856 | 3.289 | 3.668 |
| ridge | 2.633 | 3.010 | 3.642 | 3.767 | 3.892 |

## departure model vs departure model, no graph

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.002 | [-0.006, +0.002] | 0.606 | 0/5 | inconclusive |
| 3 h | -0.008 | [-0.014, -0.002] | 0.033 | 0/5 | inconclusive |
| 6 h | -0.008 | [-0.017, -0.001] | 0.224 | 0/5 | inconclusive |
| 12 h | -0.002 | [-0.007, +0.003] | 0.606 | 1/5 | inconclusive |
| 24 h | -0.015 | [-0.027, +0.005] | 0.224 | 3/5 | inconclusive |

## departure model vs departure model, shuffled wind

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.001 | [-0.003, +0.003] | 1.000 | 0/5 | inconclusive |
| 3 h | -0.002 | [-0.005, +0.002] | 1.000 | 0/5 | inconclusive |
| 6 h | -0.001 | [-0.004, +0.002] | 1.000 | 0/5 | inconclusive |
| 12 h | -0.001 | [-0.004, +0.001] | 1.000 | 0/5 | inconclusive |
| 24 h | -0.006 | [-0.019, +0.014] | 1.000 | 1/5 | inconclusive |

## departure model vs LightGBM + departure features

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.001 | [-0.016, +0.017] | 1.000 | 0/5 | inconclusive |
| 3 h | -0.004 | [-0.025, +0.020] | 1.000 | 0/5 | inconclusive |
| 6 h | +0.014 | [-0.032, +0.079] | 1.000 | 0/5 | inconclusive |
| 12 h | +0.091 | [+0.028, +0.181] | 0.115 | 0/5 | inconclusive |
| 24 h | +0.066 | [-0.003, +0.148] | 0.248 | 0/5 | inconclusive |

## departure model vs LightGBM

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.013 | [-0.030, +0.003] | 0.503 | 2/5 | inconclusive |
| 3 h | -0.022 | [-0.044, -0.001] | 0.351 | 1/5 | inconclusive |
| 6 h | -0.007 | [-0.053, +0.048] | 0.778 | 0/5 | inconclusive |
| 12 h | +0.064 | [-0.005, +0.151] | 0.445 | 0/5 | inconclusive |
| 24 h | +0.044 | [-0.045, +0.135] | 0.771 | 0/5 | inconclusive |

## departure model vs LightGBM + attention blend

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.057 | [+0.044, +0.072] | 0.000 | 0/5 | B better |
| 3 h | +0.045 | [+0.017, +0.072] | 0.010 | 0/5 | B better |
| 6 h | +0.014 | [-0.025, +0.056] | 0.600 | 0/5 | inconclusive |
| 12 h | +0.069 | [+0.006, +0.146] | 0.118 | 0/5 | inconclusive |
| 24 h | +0.045 | [-0.039, +0.121] | 0.600 | 0/5 | inconclusive |

## departure model vs ST-PIGNN v2

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.064 | [+0.049, +0.081] | 0.000 | 0/5 | B better |
| 3 h | +0.031 | [+0.006, +0.061] | 0.230 | 0/5 | inconclusive |
| 6 h | -0.009 | [-0.048, +0.037] | 0.672 | 0/5 | inconclusive |
| 12 h | -0.078 | [-0.159, +0.015] | 0.230 | 3/5 | inconclusive |
| 24 h | -0.095 | [-0.190, -0.027] | 0.090 | 5/5 | inconclusive |

## departure model vs hybrid ST-PIGNN v2 (on LightGBM)

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.001 | [-0.016, +0.012] | 1.000 | 0/5 | inconclusive |
| 3 h | -0.011 | [-0.033, +0.011] | 1.000 | 0/5 | inconclusive |
| 6 h | +0.005 | [-0.040, +0.057] | 1.000 | 0/5 | inconclusive |
| 12 h | +0.081 | [+0.007, +0.170] | 0.287 | 0/5 | inconclusive |
| 24 h | +0.020 | [-0.060, +0.104] | 1.000 | 0/5 | inconclusive |

## departure model vs ST-PIGNN v1 + daily lag

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.147 | [-0.183, -0.118] | 0.000 | 5/5 | A better |
| 3 h | -0.153 | [-0.183, -0.128] | 0.000 | 5/5 | A better |
| 6 h | -0.131 | [-0.169, -0.093] | 0.000 | 5/5 | A better |
| 12 h | -0.086 | [-0.150, -0.021] | 0.008 | 4/5 | inconclusive |
| 24 h | -0.106 | [-0.196, -0.046] | 0.008 | 5/5 | A better |

## departure model vs attention

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.046 | [+0.032, +0.063] | 0.000 | 0/5 | B better |
| 3 h | +0.019 | [-0.018, +0.058] | 0.710 | 0/5 | inconclusive |
| 6 h | -0.073 | [-0.125, -0.025] | 0.028 | 4/5 | inconclusive |
| 12 h | -0.041 | [-0.130, +0.044] | 0.710 | 1/5 | inconclusive |
| 24 h | -0.101 | [-0.204, -0.044] | 0.028 | 5/5 | A better |

## departure model vs DCRNN

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.107 | [-0.132, -0.087] | 0.000 | 5/5 | A better |
| 3 h | -0.138 | [-0.181, -0.098] | 0.000 | 5/5 | A better |
| 6 h | -0.158 | [-0.223, -0.089] | 0.000 | 5/5 | A better |
| 12 h | -0.139 | [-0.249, -0.017] | 0.022 | 5/5 | A better |
| 24 h | -0.180 | [-0.278, -0.118] | 0.000 | 5/5 | A better |

## departure model vs Graph WaveNet

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.032 | [-0.046, -0.018] | 0.000 | 5/5 | A better |
| 3 h | -0.083 | [-0.115, -0.049] | 0.000 | 5/5 | A better |
| 6 h | -0.106 | [-0.161, -0.049] | 0.001 | 5/5 | A better |
| 12 h | -0.154 | [-0.254, -0.041] | 0.010 | 5/5 | A better |
| 24 h | -0.151 | [-0.271, -0.072] | 0.010 | 5/5 | A better |

## departure model vs ridge

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.674 | [-0.927, -0.478] | 0.000 | 5/5 | A better |
| 3 h | -0.551 | [-0.699, -0.426] | 0.000 | 5/5 | A better |
| 6 h | -0.772 | [-0.919, -0.624] | 0.000 | 5/5 | A better |
| 12 h | -0.409 | [-0.552, -0.246] | 0.000 | 5/5 | A better |
| 24 h | -0.178 | [-0.256, -0.090] | 0.000 | 5/5 | A better |
