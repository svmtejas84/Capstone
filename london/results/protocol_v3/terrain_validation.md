# London terrain variants: 2024 validation

MAE in µg/m³ (5-seed ensembles, identical station-hours). Differences are A − B; negative means A is better. CI: 7-day block bootstrap; p: sign-flip, Holm within each family of 5 horizons. "A better" needs CI below 0, Holm p < 0.05 and 5/5 seeds better.

## MAE by model

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| ST-PIGNN (v3, raw-metre edges) | 2.128 | 2.683 | 3.117 | 3.478 | 3.768 |
| ST-PIGNN, scaled edges + wind, no terrain | 2.051 | 2.629 | 3.130 | 3.500 | 3.731 |
| ST-PIGNN + terrain | 2.049 | 2.616 | 3.091 | 3.476 | 3.719 |
| ST-PIGNN + shuffled terrain | 2.048 | 2.616 | 3.108 | 3.459 | 3.724 |
| attention (v3) | 1.907 | 2.532 | 3.062 | 3.449 | 3.741 |
| attention + terrain bias | 1.905 | 2.548 | 3.059 | 3.482 | 3.770 |
| attention + shuffled terrain | 1.902 | 2.540 | 3.068 | 3.474 | 3.765 |
| LightGBM (v3) | 2.010 | 2.579 | 3.042 | 3.479 | 3.764 |
| LightGBM + upwind PM2.5 | 2.004 | 2.577 | 3.046 | 3.478 | 3.767 |
| LightGBM + upwind terrain | 2.005 | 2.575 | 3.043 | 3.479 | 3.769 |
| LightGBM + shuffled terrain | 2.004 | 2.575 | 3.047 | 3.479 | 3.770 |
| v3 blend | 1.906 | 2.516 | 3.010 | 3.422 | 3.717 |
| terrain blend | 1.904 | 2.528 | 3.010 | 3.438 | 3.731 |

## gnn: real vs shuffled terrain

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | +0.001 | [-0.004, +0.006] | 1.000 | 2/5 | inconclusive |
| 3 h | +0.000 | [-0.011, +0.009] | 1.000 | 2/5 | inconclusive |
| 6 h | -0.017 | [-0.044, +0.003] | 1.000 | 3/5 | inconclusive |
| 12 h | +0.018 | [-0.010, +0.048] | 1.000 | 0/5 | inconclusive |
| 24 h | -0.005 | [-0.021, +0.017] | 1.000 | 3/5 | inconclusive |

## gnn: terrain vs no terrain

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | -0.003 | [-0.009, +0.004] | 0.732 | 3/5 | inconclusive |
| 3 h | -0.013 | [-0.026, -0.002] | 0.130 | 5/5 | inconclusive |
| 6 h | -0.039 | [-0.068, -0.017] | 0.015 | 4/5 | inconclusive |
| 12 h | -0.024 | [-0.058, +0.010] | 0.732 | 5/5 | inconclusive |
| 24 h | -0.012 | [-0.031, +0.010] | 0.732 | 3/5 | inconclusive |

## gnn: scaled edges vs v3 edges

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | -0.076 | [-0.097, -0.060] | 0.000 | 5/5 | A better |
| 3 h | -0.054 | [-0.078, -0.036] | 0.000 | 4/5 | inconclusive |
| 6 h | +0.013 | [-0.028, +0.065] | 0.919 | 1/5 | inconclusive |
| 12 h | +0.022 | [-0.032, +0.080] | 0.919 | 0/5 | inconclusive |
| 24 h | -0.037 | [-0.096, +0.016] | 0.695 | 3/5 | inconclusive |

## gnn: terrain model vs v3 model

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | -0.079 | [-0.096, -0.066] | 0.000 | 5/5 | A better |
| 3 h | -0.067 | [-0.092, -0.049] | 0.000 | 5/5 | A better |
| 6 h | -0.026 | [-0.057, +0.010] | 0.247 | 1/5 | inconclusive |
| 12 h | -0.002 | [-0.066, +0.069] | 0.961 | 0/5 | inconclusive |
| 24 h | -0.049 | [-0.096, -0.006] | 0.163 | 3/5 | inconclusive |

## attention: real vs shuffled terrain

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | +0.003 | [-0.000, +0.007] | 0.489 | 3/5 | inconclusive |
| 3 h | +0.008 | [+0.001, +0.015] | 0.250 | 2/5 | inconclusive |
| 6 h | -0.010 | [-0.031, +0.004] | 0.741 | 4/5 | inconclusive |
| 12 h | +0.009 | [-0.003, +0.024] | 0.741 | 2/5 | inconclusive |
| 24 h | +0.006 | [-0.009, +0.021] | 0.741 | 3/5 | inconclusive |

## attention: terrain vs v3

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | -0.002 | [-0.007, +0.004] | 1.000 | 3/5 | inconclusive |
| 3 h | +0.016 | [+0.003, +0.029] | 0.282 | 2/5 | inconclusive |
| 6 h | -0.004 | [-0.019, +0.011] | 1.000 | 4/5 | inconclusive |
| 12 h | +0.033 | [+0.006, +0.075] | 0.247 | 2/5 | inconclusive |
| 24 h | +0.030 | [-0.010, +0.097] | 1.000 | 1/5 | inconclusive |

## lgbm: real vs shuffled terrain

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | +0.001 | [-0.001, +0.004] | 1.000 | 2/5 | inconclusive |
| 3 h | +0.000 | [-0.003, +0.003] | 1.000 | 3/5 | inconclusive |
| 6 h | -0.005 | [-0.010, -0.000] | 0.356 | 5/5 | inconclusive |
| 12 h | +0.000 | [-0.004, +0.006] | 1.000 | 2/5 | inconclusive |
| 24 h | -0.001 | [-0.007, +0.006] | 1.000 | 3/5 | inconclusive |

## lgbm: terrain vs upwind only

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | +0.001 | [-0.000, +0.003] | 0.617 | 2/5 | inconclusive |
| 3 h | -0.002 | [-0.006, +0.002] | 1.000 | 3/5 | inconclusive |
| 6 h | -0.003 | [-0.008, +0.002] | 0.714 | 4/5 | inconclusive |
| 12 h | +0.001 | [-0.005, +0.007] | 1.000 | 2/5 | inconclusive |
| 24 h | +0.001 | [-0.007, +0.010] | 1.000 | 1/5 | inconclusive |

## lgbm: upwind only vs v3

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | -0.006 | [-0.010, -0.003] | 0.001 | 5/5 | A better |
| 3 h | -0.002 | [-0.006, +0.001] | 0.995 | 4/5 | inconclusive |
| 6 h | +0.004 | [-0.002, +0.011] | 0.995 | 2/5 | inconclusive |
| 12 h | -0.001 | [-0.006, +0.005] | 0.995 | 4/5 | inconclusive |
| 24 h | +0.003 | [-0.002, +0.009] | 0.995 | 1/5 | inconclusive |

## blend: terrain blend vs v3 blend

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | -0.002 | [-0.007, +0.003] | 1.000 | 4/5 | inconclusive |
| 3 h | +0.012 | [+0.004, +0.021] | 0.162 | 2/5 | inconclusive |
| 6 h | +0.000 | [-0.006, +0.007] | 1.000 | 2/5 | inconclusive |
| 12 h | +0.016 | [+0.001, +0.039] | 0.504 | 2/5 | inconclusive |
| 24 h | +0.014 | [-0.008, +0.050] | 1.000 | 2/5 | inconclusive |

## Terrain blend weights (chosen on 2024)

| Horizon | LightGBM weight | Validation MAE |
|---|---|---|
| 1 h | 0.1 | 1.904 |
| 3 h | 0.4 | 2.528 |
| 6 h | 0.6 | 3.010 |
| 12 h | 0.5 | 3.438 |
| 24 h | 0.5 | 3.731 |
