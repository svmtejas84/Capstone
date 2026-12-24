# Bengaluru: ST-PIGNN v2 without station embedding (post-hoc)

Designed and tuned on validation after the single 2026 scoring of protocol v4, so the 2026 numbers are post-hoc. Settings per horizon: {"1": {"dim": 64, "dropout": 0.2, "lr": 0.001, "validation_mae": 7.772864958373198}, "12": {"dim": 32, "dropout": 0.2, "lr": 0.0003, "validation_mae": 11.86119761974265}, "24": {"dim": 32, "dropout": 0.2, "lr": 0.001, "validation_mae": 11.080483757801254}, "3": {"dim": 32, "dropout": 0.2, "lr": 0.0003, "validation_mae": 9.739110048983772}, "6": {"dim": 32, "dropout": 0.2, "lr": 0.001, "validation_mae": 11.164685295127866}}.

## validation MAE (µg/m³, 5-seed ensembles, common pairs)

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| ST-PIGNN v2 without station embedding (post-hoc) | 7.684 | 9.557 | 10.806 | 11.698 | 10.945 |
| ST-PIGNN v2 | 9.393 | 11.139 | 12.711 | 14.101 | 12.521 |
| hybrid ST-PIGNN v2 (on LightGBM) | 7.273 | 8.686 | 9.571 | 10.127 | 10.649 |
| LightGBM | 7.273 | 8.685 | 9.571 | 10.146 | 10.652 |
| ST-PIGNN v1 + daily lag | 7.948 | 9.520 | 10.332 | 10.774 | 11.059 |
| attention | 8.545 | 10.836 | 12.425 | 13.897 | 11.623 |
| DCRNN | 8.497 | 10.947 | 12.698 | 13.582 | 11.464 |
| Graph WaveNet | 8.216 | 10.994 | 12.940 | 14.584 | 12.656 |
| LightGBM + attention blend | 7.273 | 8.685 | 9.571 | 10.146 | 10.615 |
| ridge | 8.696 | 11.022 | 12.707 | 13.170 | 11.628 |

## test MAE (µg/m³, 5-seed ensembles, common pairs)

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| ST-PIGNN v2 without station embedding (post-hoc) | 6.541 | 8.334 | 9.496 | 10.280 | 10.187 |
| ST-PIGNN v2 | 8.311 | 9.282 | 10.696 | 11.480 | 11.995 |
| hybrid ST-PIGNN v2 (on LightGBM) | 6.175 | 7.454 | 8.210 | 8.887 | 9.552 |
| LightGBM | 6.174 | 7.454 | 8.215 | 8.890 | 9.568 |
| ST-PIGNN v1 + daily lag | 6.653 | 8.235 | 9.193 | 9.752 | 9.491 |
| attention | 7.321 | 9.097 | 10.792 | 10.944 | 12.105 |
| DCRNN | 7.063 | 9.286 | 10.234 | 10.979 | 10.145 |
| Graph WaveNet | 6.967 | 9.298 | 10.264 | 11.510 | 11.611 |
| LightGBM + attention blend | 6.174 | 7.454 | 8.215 | 8.890 | 9.652 |
| ridge | 7.127 | 9.011 | 10.028 | 10.131 | 9.564 |

### v2 without embedding vs ST-PIGNN v2 (2026, post-hoc)

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -1.770 | [-2.035, -1.483] | 0.000 | 5/5 | A better |
| 3 h | -0.948 | [-1.149, -0.723] | 0.000 | 5/5 | A better |
| 6 h | -1.200 | [-1.464, -0.879] | 0.000 | 5/5 | A better |
| 12 h | -1.200 | [-1.607, -0.693] | 0.000 | 4/5 | inconclusive |
| 24 h | -1.808 | [-2.215, -1.346] | 0.000 | 5/5 | A better |

### v2 without embedding vs LightGBM (2026, post-hoc)

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.367 | [+0.268, +0.434] | 0.000 | 0/5 | B better |
| 3 h | +0.880 | [+0.677, +1.042] | 0.000 | 0/5 | B better |
| 6 h | +1.281 | [+1.007, +1.506] | 0.000 | 0/5 | B better |
| 12 h | +1.389 | [+1.061, +1.752] | 0.000 | 0/5 | B better |
| 24 h | +0.619 | [+0.381, +0.905] | 0.000 | 0/5 | B better |

### v2 without embedding vs LightGBM + attention blend (2026, post-hoc)

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | +0.367 | [+0.268, +0.434] | 0.000 | 0/5 | B better |
| 3 h | +0.880 | [+0.677, +1.042] | 0.000 | 0/5 | B better |
| 6 h | +1.281 | [+1.007, +1.506] | 0.000 | 0/5 | B better |
| 12 h | +1.389 | [+1.061, +1.752] | 0.000 | 0/5 | B better |
| 24 h | +0.535 | [+0.313, +0.787] | 0.000 | 0/5 | B better |

### v2 without embedding vs ST-PIGNN v1 + daily lag (2026, post-hoc)

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.113 | [-0.171, -0.043] | 0.006 | 1/5 | inconclusive |
| 3 h | +0.099 | [-0.027, +0.202] | 0.089 | 0/5 | inconclusive |
| 6 h | +0.302 | [+0.109, +0.465] | 0.006 | 0/5 | B better |
| 12 h | +0.528 | [+0.295, +0.726] | 0.001 | 0/5 | B better |
| 24 h | +0.696 | [+0.351, +1.184] | 0.001 | 0/5 | B better |

### v2 without embedding vs ridge (2026, post-hoc)

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.586 | [-0.747, -0.365] | 0.000 | 5/5 | A better |
| 3 h | -0.677 | [-0.921, -0.313] | 0.000 | 5/5 | A better |
| 6 h | -0.533 | [-0.833, -0.081] | 0.015 | 4/5 | inconclusive |
| 12 h | +0.149 | [-0.235, +0.694] | 0.549 | 1/5 | inconclusive |
| 24 h | +0.623 | [+0.147, +1.306] | 0.025 | 0/5 | B better |

### v2 without embedding vs DCRNN (2026, post-hoc)

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.522 | [-0.607, -0.419] | 0.000 | 5/5 | A better |
| 3 h | -0.952 | [-1.092, -0.759] | 0.000 | 5/5 | A better |
| 6 h | -0.739 | [-0.939, -0.418] | 0.000 | 5/5 | A better |
| 12 h | -0.699 | [-1.007, -0.252] | 0.005 | 4/5 | inconclusive |
| 24 h | +0.042 | [-0.151, +0.246] | 0.680 | 0/5 | inconclusive |

### v2 without embedding vs Graph WaveNet (2026, post-hoc)

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.426 | [-0.533, -0.305] | 0.000 | 5/5 | A better |
| 3 h | -0.964 | [-1.317, -0.600] | 0.000 | 5/5 | A better |
| 6 h | -0.768 | [-1.086, -0.412] | 0.000 | 5/5 | A better |
| 12 h | -1.230 | [-1.714, -0.610] | 0.000 | 4/5 | inconclusive |
| 24 h | -1.424 | [-1.980, -0.810] | 0.000 | 5/5 | A better |

### v2 without embedding vs attention (2026, post-hoc)

| Horizon | A − B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|
| 1 h | -0.780 | [-0.884, -0.643] | 0.000 | 5/5 | A better |
| 3 h | -0.762 | [-0.901, -0.598] | 0.000 | 5/5 | A better |
| 6 h | -1.296 | [-1.579, -1.057] | 0.000 | 5/5 | A better |
| 12 h | -0.665 | [-0.911, -0.297] | 0.000 | 4/5 | inconclusive |
| 24 h | -1.918 | [-2.416, -1.509] | 0.000 | 5/5 | A better |
