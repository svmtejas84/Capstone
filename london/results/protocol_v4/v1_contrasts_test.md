# ST-PIGNN v1 + daily lag on the 2026 test, protocol v4 (post-hoc tests on saved predictions)

| Contrast | h | A - B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|---|
| v1 vs persistence | 1 | -0.286 | [-0.318, -0.246] | 0.000 | 5/5 | A better |
| v1 vs persistence | 3 | -0.464 | [-0.520, -0.390] | 0.000 | 5/5 | A better |
| v1 vs persistence | 6 | -0.698 | [-0.799, -0.575] | 0.000 | 5/5 | A better |
| v1 vs persistence | 12 | -0.853 | [-1.002, -0.700] | 0.000 | 5/5 | A better |
| v1 vs persistence | 24 | -1.016 | [-1.333, -0.726] | 0.000 | 5/5 | A better |
| v2 vs persistence | 1 | -0.497 | [-0.535, -0.456] | 0.000 | 5/5 | A better |
| v2 vs persistence | 3 | -0.648 | [-0.704, -0.575] | 0.000 | 5/5 | A better |
| v2 vs persistence | 6 | -0.820 | [-0.904, -0.715] | 0.000 | 5/5 | A better |
| v2 vs persistence | 12 | -0.861 | [-1.001, -0.729] | 0.000 | 5/5 | A better |
| v2 vs persistence | 24 | -1.027 | [-1.347, -0.738] | 0.000 | 5/5 | A better |
| v1 vs ridge | 1 | -0.527 | [-0.767, -0.348] | 0.000 | 5/5 | A better |
| v1 vs ridge | 3 | -0.398 | [-0.524, -0.286] | 0.000 | 5/5 | A better |
| v1 vs ridge | 6 | -0.641 | [-0.787, -0.493] | 0.000 | 5/5 | A better |
| v1 vs ridge | 12 | -0.323 | [-0.434, -0.184] | 0.000 | 5/5 | A better |
| v1 vs ridge | 24 | -0.072 | [-0.163, +0.052] | 0.201 | 4/5 | inconclusive |
| v1 vs attn | 1 | +0.193 | [+0.158, +0.238] | 0.000 | 0/5 | B better |
| v1 vs attn | 3 | +0.173 | [+0.125, +0.232] | 0.000 | 0/5 | B better |
| v1 vs attn | 6 | +0.058 | [+0.007, +0.103] | 0.058 | 0/5 | inconclusive |
| v1 vs attn | 12 | +0.044 | [-0.011, +0.098] | 0.212 | 0/5 | inconclusive |
| v1 vs attn | 24 | +0.005 | [-0.058, +0.062] | 0.880 | 0/5 | inconclusive |
| v1 vs dcrnn | 1 | +0.040 | [+0.021, +0.062] | 0.002 | 0/5 | B better |
| v1 vs dcrnn | 3 | +0.015 | [-0.021, +0.052] | 0.577 | 0/5 | inconclusive |
| v1 vs dcrnn | 6 | -0.027 | [-0.080, +0.027] | 0.577 | 1/5 | inconclusive |
| v1 vs dcrnn | 12 | -0.054 | [-0.122, +0.031] | 0.557 | 4/5 | inconclusive |
| v1 vs dcrnn | 24 | -0.074 | [-0.173, +0.004] | 0.398 | 4/5 | inconclusive |
| v1 vs gwnet | 1 | +0.115 | [+0.091, +0.146] | 0.000 | 0/5 | B better |
| v1 vs gwnet | 3 | +0.070 | [+0.040, +0.103] | 0.000 | 0/5 | B better |
| v1 vs gwnet | 6 | +0.025 | [-0.021, +0.072] | 0.438 | 0/5 | inconclusive |
| v1 vs gwnet | 12 | -0.068 | [-0.124, +0.002] | 0.144 | 4/5 | inconclusive |
| v1 vs gwnet | 24 | -0.045 | [-0.119, +0.026] | 0.438 | 4/5 | inconclusive |
| v1 vs lgbm | 1 | +0.134 | [+0.113, +0.161] | 0.000 | 0/5 | B better |
| v1 vs lgbm | 3 | +0.131 | [+0.102, +0.163] | 0.000 | 0/5 | B better |
| v1 vs lgbm | 6 | +0.124 | [+0.069, +0.187] | 0.000 | 0/5 | B better |
| v1 vs lgbm | 12 | +0.149 | [+0.071, +0.244] | 0.002 | 0/5 | B better |
| v1 vs lgbm | 24 | +0.149 | [+0.063, +0.269] | 0.003 | 0/5 | B better |
| v1 vs blend | 1 | +0.204 | [+0.170, +0.246] | 0.000 | 0/5 | B better |
| v1 vs blend | 3 | +0.198 | [+0.160, +0.245] | 0.000 | 0/5 | B better |
| v1 vs blend | 6 | +0.145 | [+0.101, +0.193] | 0.000 | 0/5 | B better |
| v1 vs blend | 12 | +0.155 | [+0.101, +0.215] | 0.000 | 0/5 | B better |
| v1 vs blend | 24 | +0.151 | [+0.077, +0.253] | 0.000 | 0/5 | B better |
| v1 vs v2 | 1 | +0.211 | [+0.174, +0.258] | 0.000 | 0/5 | B better |
| v1 vs v2 | 3 | +0.185 | [+0.151, +0.229] | 0.000 | 0/5 | B better |
| v1 vs v2 | 6 | +0.122 | [+0.079, +0.175] | 0.000 | 0/5 | B better |
| v1 vs v2 | 12 | +0.008 | [-0.045, +0.078] | 1.000 | 0/5 | inconclusive |
| v1 vs v2 | 24 | +0.011 | [-0.056, +0.084] | 1.000 | 0/5 | inconclusive |

Persistence MAE: 1 h 2.393, 3 h 3.076, 6 h 3.699, 12 h 4.297, 24 h 4.835
