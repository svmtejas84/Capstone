# London terrain variants: POST-TEST 2025 (exploratory: 2025 was scored once before these variants existed)

MAE in µg/m³ (5-seed ensembles, identical station-hours). Differences are A − B; negative means A is better. CI: 7-day block bootstrap; p: sign-flip, Holm within each family of 5 horizons. "A better" needs CI below 0, Holm p < 0.05 and 5/5 seeds better.

## MAE by model

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| ST-PIGNN (v3, raw-metre edges) | 2.343 | 2.942 | 3.489 | 3.975 | 4.502 |
| ST-PIGNN, scaled edges + wind, no terrain | 2.271 | 2.871 | 3.456 | 4.003 | 4.498 |
| ST-PIGNN + terrain | 2.278 | 2.854 | 3.397 | 3.945 | 4.470 |
| ST-PIGNN + shuffled terrain | 2.276 | 2.859 | 3.425 | 3.962 | 4.424 |
| attention (v3) | 2.141 | 2.859 | 3.430 | 3.921 | 4.452 |
| attention + terrain bias | 2.132 | 2.862 | 3.416 | 4.040 | 4.693 |
| attention + shuffled terrain | 2.143 | 2.856 | 3.476 | 4.001 | 4.659 |
| LightGBM (v3) | 2.225 | 2.795 | 3.339 | 3.877 | 4.351 |
| LightGBM + upwind PM2.5 | 2.222 | 2.793 | 3.343 | 3.873 | 4.356 |
| LightGBM + upwind terrain | 2.221 | 2.795 | 3.343 | 3.874 | 4.350 |
| LightGBM + shuffled terrain | 2.220 | 2.793 | 3.346 | 3.874 | 4.351 |
| v3 blend | 2.136 | 2.794 | 3.322 | 3.848 | 4.354 |
| terrain blend | 2.125 | 2.782 | 3.316 | 3.879 | 4.421 |

## gnn: real vs shuffled terrain

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | +0.001 | [-0.008, +0.008] | 1.000 | 2/5 | inconclusive |
| 3 h | -0.005 | [-0.028, +0.013] | 1.000 | 2/5 | inconclusive |
| 6 h | -0.028 | [-0.063, +0.000] | 0.317 | 4/5 | inconclusive |
| 12 h | -0.017 | [-0.049, +0.013] | 0.795 | 3/5 | inconclusive |
| 24 h | +0.046 | [+0.014, +0.088] | 0.036 | 0/5 | B better |

## gnn: terrain vs no terrain

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | +0.006 | [-0.006, +0.021] | 0.413 | 2/5 | inconclusive |
| 3 h | -0.016 | [-0.031, -0.003] | 0.113 | 5/5 | inconclusive |
| 6 h | -0.059 | [-0.089, -0.030] | 0.000 | 4/5 | inconclusive |
| 12 h | -0.058 | [-0.095, -0.021] | 0.009 | 5/5 | A better |
| 24 h | -0.028 | [-0.053, +0.005] | 0.129 | 4/5 | inconclusive |

## gnn: scaled edges vs v3 edges

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | -0.071 | [-0.098, -0.051] | 0.000 | 5/5 | A better |
| 3 h | -0.072 | [-0.102, -0.043] | 0.000 | 4/5 | inconclusive |
| 6 h | -0.033 | [-0.078, +0.017] | 0.349 | 3/5 | inconclusive |
| 12 h | +0.028 | [-0.046, +0.102] | 0.910 | 0/5 | inconclusive |
| 24 h | -0.004 | [-0.064, +0.049] | 0.910 | 0/5 | inconclusive |

## gnn: terrain model vs v3 model

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | -0.065 | [-0.080, -0.054] | 0.000 | 5/5 | A better |
| 3 h | -0.088 | [-0.115, -0.065] | 0.000 | 5/5 | A better |
| 6 h | -0.092 | [-0.138, -0.042] | 0.001 | 4/5 | inconclusive |
| 12 h | -0.030 | [-0.089, +0.030] | 0.365 | 1/5 | inconclusive |
| 24 h | -0.032 | [-0.080, +0.021] | 0.365 | 1/5 | inconclusive |

## attention: real vs shuffled terrain

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | -0.011 | [-0.018, -0.005] | 0.001 | 3/5 | inconclusive |
| 3 h | +0.006 | [-0.005, +0.017] | 0.328 | 3/5 | inconclusive |
| 6 h | -0.060 | [-0.093, -0.032] | 0.000 | 4/5 | inconclusive |
| 12 h | +0.039 | [+0.025, +0.055] | 0.000 | 2/5 | B better |
| 24 h | +0.034 | [+0.017, +0.057] | 0.003 | 2/5 | B better |

## attention: terrain vs v3

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | -0.009 | [-0.021, +0.001] | 0.245 | 3/5 | inconclusive |
| 3 h | +0.003 | [-0.030, +0.025] | 1.000 | 3/5 | inconclusive |
| 6 h | -0.014 | [-0.056, +0.017] | 1.000 | 3/5 | inconclusive |
| 12 h | +0.119 | [+0.078, +0.165] | 0.000 | 1/5 | B better |
| 24 h | +0.241 | [+0.141, +0.382] | 0.000 | 0/5 | B better |

## lgbm: real vs shuffled terrain

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | +0.001 | [-0.003, +0.004] | 1.000 | 3/5 | inconclusive |
| 3 h | +0.002 | [-0.004, +0.010] | 1.000 | 2/5 | inconclusive |
| 6 h | -0.002 | [-0.008, +0.005] | 1.000 | 5/5 | inconclusive |
| 12 h | +0.000 | [-0.004, +0.003] | 1.000 | 3/5 | inconclusive |
| 24 h | -0.001 | [-0.006, +0.003] | 1.000 | 3/5 | inconclusive |

## lgbm: terrain vs upwind only

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | -0.002 | [-0.005, +0.001] | 1.000 | 3/5 | inconclusive |
| 3 h | +0.003 | [-0.003, +0.013] | 1.000 | 2/5 | inconclusive |
| 6 h | +0.000 | [-0.007, +0.007] | 1.000 | 1/5 | inconclusive |
| 12 h | +0.002 | [-0.007, +0.010] | 1.000 | 2/5 | inconclusive |
| 24 h | -0.006 | [-0.018, +0.004] | 1.000 | 3/5 | inconclusive |

## lgbm: upwind only vs v3

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | -0.003 | [-0.007, +0.001] | 0.727 | 3/5 | inconclusive |
| 3 h | -0.002 | [-0.010, +0.003] | 0.999 | 4/5 | inconclusive |
| 6 h | +0.004 | [-0.003, +0.011] | 0.999 | 2/5 | inconclusive |
| 12 h | -0.004 | [-0.012, +0.004] | 0.999 | 3/5 | inconclusive |
| 24 h | +0.005 | [-0.001, +0.013] | 0.999 | 1/5 | inconclusive |

## blend: terrain blend vs v3 blend

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | -0.010 | [-0.022, -0.001] | 0.117 | 3/5 | inconclusive |
| 3 h | -0.012 | [-0.032, +0.002] | 0.477 | 3/5 | inconclusive |
| 6 h | -0.006 | [-0.021, +0.005] | 0.477 | 2/5 | inconclusive |
| 12 h | +0.031 | [+0.012, +0.051] | 0.010 | 2/5 | B better |
| 24 h | +0.067 | [+0.026, +0.127] | 0.040 | 0/5 | B better |
