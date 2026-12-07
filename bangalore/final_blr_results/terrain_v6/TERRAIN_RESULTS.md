# Bengaluru terrain variants (V5 final model + SRTM terrain)

MAE in µg/m³, 5-seed ensembles on identical station-hours. A − B < 0 means A is better. Validation selects; the test period was exposed in earlier rounds, so test rows are exploratory.

## Validation: MAE

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| V5 final (ST-PIGNN + daily lag) | 4.064 | 5.054 | 5.533 | 5.630 | 5.913 |
| scaled edges + wind, no terrain | 4.002 | 5.075 | 5.681 | 5.952 | 6.173 |
| + SRTM terrain | 4.066 | 5.034 | 5.680 | 6.055 | 6.216 |
| + shuffled terrain | 4.046 | 5.013 | 5.673 | 6.064 | 6.222 |

### Validation: real vs shuffled terrain (+ SRTM terrain − + shuffled terrain)

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | +0.020 | [-0.030, +0.089] | 1.000 | 2/5 | inconclusive |
| 3 h | +0.021 | [-0.004, +0.067] | 1.000 | 2/5 | inconclusive |
| 6 h | +0.007 | [-0.071, +0.133] | 1.000 | 3/5 | inconclusive |
| 12 h | -0.009 | [-0.076, +0.052] | 1.000 | 3/5 | inconclusive |
| 24 h | -0.006 | [-0.055, +0.067] | 1.000 | 3/5 | inconclusive |

### Validation: terrain vs no terrain (+ SRTM terrain − scaled edges + wind, no terrain)

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | +0.065 | [-0.013, +0.181] | 1.000 | 0/5 | inconclusive |
| 3 h | -0.041 | [-0.104, +0.082] | 1.000 | 2/5 | inconclusive |
| 6 h | -0.001 | [-0.146, +0.224] | 1.000 | 3/5 | inconclusive |
| 12 h | +0.103 | [-0.039, +0.325] | 1.000 | 1/5 | inconclusive |
| 24 h | +0.043 | [-0.046, +0.198] | 1.000 | 3/5 | inconclusive |

### Validation: scaled edges vs V5 edges (scaled edges + wind, no terrain − V5 final (ST-PIGNN + daily lag))

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | -0.062 | [-0.107, -0.000] | 0.092 | 5/5 | inconclusive |
| 3 h | +0.021 | [-0.053, +0.119] | 0.647 | 0/5 | inconclusive |
| 6 h | +0.148 | [+0.061, +0.300] | 0.032 | 0/5 | B better |
| 12 h | +0.322 | [+0.171, +0.499] | 0.028 | 0/5 | B better |
| 24 h | +0.260 | [+0.061, +0.504] | 0.063 | 0/5 | inconclusive |

### Validation: terrain model vs V5 final (+ SRTM terrain − V5 final (ST-PIGNN + daily lag))

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | +0.002 | [-0.084, +0.128] | 1.000 | 0/5 | inconclusive |
| 3 h | -0.020 | [-0.143, +0.182] | 1.000 | 0/5 | inconclusive |
| 6 h | +0.147 | [-0.054, +0.473] | 0.802 | 0/5 | inconclusive |
| 12 h | +0.425 | [+0.217, +0.750] | 0.029 | 0/5 | B better |
| 24 h | +0.303 | [+0.106, +0.596] | 0.070 | 0/5 | inconclusive |

## Test: MAE

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| V5 final (ST-PIGNN + daily lag) | 10.583 | 12.814 | 14.105 | 14.938 | 13.915 |
| scaled edges + wind, no terrain | 10.460 | 12.922 | 14.430 | 15.757 | 14.775 |
| + SRTM terrain | 10.654 | 13.147 | 14.819 | 15.966 | 15.051 |
| + shuffled terrain | 10.645 | 13.102 | 14.800 | 16.180 | 15.095 |

### Test: real vs shuffled terrain (+ SRTM terrain − + shuffled terrain)

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | +0.009 | [-0.058, +0.058] | 1.000 | 2/5 | inconclusive |
| 3 h | +0.045 | [-0.062, +0.128] | 1.000 | 1/5 | inconclusive |
| 6 h | +0.019 | [-0.150, +0.158] | 1.000 | 1/5 | inconclusive |
| 12 h | -0.214 | [-0.365, -0.096] | 0.012 | 4/5 | inconclusive |
| 24 h | -0.044 | [-0.159, +0.035] | 1.000 | 3/5 | inconclusive |

### Test: terrain vs no terrain (+ SRTM terrain − scaled edges + wind, no terrain)

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | +0.194 | [+0.128, +0.276] | 0.001 | 1/5 | B better |
| 3 h | +0.225 | [+0.157, +0.310] | 0.000 | 0/5 | B better |
| 6 h | +0.389 | [+0.257, +0.556] | 0.001 | 0/5 | B better |
| 12 h | +0.208 | [+0.108, +0.334] | 0.004 | 1/5 | B better |
| 24 h | +0.276 | [+0.096, +0.498] | 0.015 | 1/5 | B better |

### Test: scaled edges vs V5 edges (scaled edges + wind, no terrain − V5 final (ST-PIGNN + daily lag))

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | -0.123 | [-0.212, -0.048] | 0.012 | 4/5 | inconclusive |
| 3 h | +0.108 | [+0.012, +0.208] | 0.031 | 0/5 | B better |
| 6 h | +0.324 | [+0.164, +0.480] | 0.001 | 0/5 | B better |
| 12 h | +0.820 | [+0.579, +1.081] | 0.000 | 0/5 | B better |
| 24 h | +0.860 | [+0.552, +1.175] | 0.001 | 0/5 | B better |

### Test: terrain model vs V5 final (+ SRTM terrain − V5 final (ST-PIGNN + daily lag))

| Horizon | A − B | 95% CI | Holm p | Seeds better | Result |
|---|---|---|---|---|---|
| 1 h | +0.071 | [-0.000, +0.134] | 0.060 | 1/5 | inconclusive |
| 3 h | +0.333 | [+0.245, +0.433] | 0.000 | 0/5 | B better |
| 6 h | +0.714 | [+0.554, +0.890] | 0.000 | 0/5 | B better |
| 12 h | +1.028 | [+0.795, +1.320] | 0.000 | 0/5 | B better |
| 24 h | +1.136 | [+0.879, +1.432] | 0.000 | 0/5 | B better |
