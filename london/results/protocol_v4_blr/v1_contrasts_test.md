# ST-PIGNN v1 + daily lag on the 2026 test, protocol v4_blr (post-hoc tests on saved predictions)

| Contrast | h | A - B | 95% CI | Holm p | Seeds | Result |
|---|---|---|---|---|---|---|
| v1 vs persistence | 1 | -0.373 | [-0.509, -0.221] | 0.000 | 5/5 | A better |
| v1 vs persistence | 3 | -1.107 | [-1.442, -0.725] | 0.000 | 5/5 | A better |
| v1 vs persistence | 6 | -1.628 | [-2.134, -1.016] | 0.000 | 5/5 | A better |
| v1 vs persistence | 12 | -1.560 | [-2.141, -0.820] | 0.000 | 5/5 | A better |
| v1 vs persistence | 24 | -0.807 | [-1.172, -0.493] | 0.000 | 5/5 | A better |
| v2 vs persistence | 1 | +1.285 | [+1.002, +1.571] | 0.000 | 0/5 | B better |
| v2 vs persistence | 3 | -0.060 | [-0.329, +0.243] | 1.000 | 0/5 | inconclusive |
| v2 vs persistence | 6 | -0.125 | [-0.491, +0.310] | 1.000 | 2/5 | inconclusive |
| v2 vs persistence | 12 | +0.169 | [-0.280, +0.733] | 1.000 | 0/5 | inconclusive |
| v2 vs persistence | 24 | +1.697 | [+1.194, +2.184] | 0.000 | 0/5 | B better |
| v1 vs ridge | 1 | -0.474 | [-0.619, -0.273] | 0.000 | 5/5 | A better |
| v1 vs ridge | 3 | -0.776 | [-1.071, -0.350] | 0.001 | 5/5 | A better |
| v1 vs ridge | 6 | -0.835 | [-1.220, -0.245] | 0.005 | 5/5 | A better |
| v1 vs ridge | 12 | -0.379 | [-0.866, +0.320] | 0.435 | 5/5 | inconclusive |
| v1 vs ridge | 24 | -0.073 | [-0.301, +0.203] | 0.589 | 3/5 | inconclusive |
| v1 vs attn | 1 | -0.667 | [-0.761, -0.548] | 0.000 | 5/5 | A better |
| v1 vs attn | 3 | -0.861 | [-1.027, -0.648] | 0.000 | 5/5 | A better |
| v1 vs attn | 6 | -1.598 | [-1.896, -1.294] | 0.000 | 5/5 | A better |
| v1 vs attn | 12 | -1.193 | [-1.516, -0.754] | 0.000 | 5/5 | A better |
| v1 vs attn | 24 | -2.614 | [-3.366, -2.073] | 0.000 | 5/5 | A better |
| v1 vs dcrnn | 1 | -0.410 | [-0.501, -0.308] | 0.000 | 5/5 | A better |
| v1 vs dcrnn | 3 | -1.051 | [-1.231, -0.813] | 0.000 | 5/5 | A better |
| v1 vs dcrnn | 6 | -1.041 | [-1.317, -0.608] | 0.000 | 5/5 | A better |
| v1 vs dcrnn | 12 | -1.227 | [-1.620, -0.673] | 0.000 | 5/5 | A better |
| v1 vs dcrnn | 24 | -0.654 | [-1.038, -0.367] | 0.000 | 5/5 | A better |
| v1 vs gwnet | 1 | -0.313 | [-0.413, -0.202] | 0.000 | 5/5 | A better |
| v1 vs gwnet | 3 | -1.063 | [-1.454, -0.646] | 0.000 | 5/5 | A better |
| v1 vs gwnet | 6 | -1.071 | [-1.461, -0.606] | 0.000 | 5/5 | A better |
| v1 vs gwnet | 12 | -1.759 | [-2.365, -0.996] | 0.000 | 5/5 | A better |
| v1 vs gwnet | 24 | -2.120 | [-2.750, -1.478] | 0.000 | 5/5 | A better |
| v1 vs lgbm | 1 | +0.479 | [+0.349, +0.571] | 0.000 | 0/5 | B better |
| v1 vs lgbm | 3 | +0.781 | [+0.597, +0.934] | 0.000 | 0/5 | B better |
| v1 vs lgbm | 6 | +0.978 | [+0.729, +1.229] | 0.000 | 0/5 | B better |
| v1 vs lgbm | 12 | +0.861 | [+0.548, +1.231] | 0.000 | 0/5 | B better |
| v1 vs lgbm | 24 | -0.077 | [-0.368, +0.132] | 0.599 | 3/5 | inconclusive |
| v1 vs blend | 1 | +0.479 | [+0.349, +0.571] | 0.000 | 0/5 | B better |
| v1 vs blend | 3 | +0.781 | [+0.597, +0.934] | 0.000 | 0/5 | B better |
| v1 vs blend | 6 | +0.978 | [+0.729, +1.229] | 0.000 | 0/5 | B better |
| v1 vs blend | 12 | +0.861 | [+0.548, +1.231] | 0.000 | 0/5 | B better |
| v1 vs blend | 24 | -0.161 | [-0.475, +0.052] | 0.278 | 4/5 | inconclusive |
| v1 vs v2 | 1 | -1.658 | [-1.903, -1.391] | 0.000 | 5/5 | A better |
| v1 vs v2 | 3 | -1.047 | [-1.301, -0.763] | 0.000 | 5/5 | A better |
| v1 vs v2 | 6 | -1.502 | [-1.862, -1.039] | 0.000 | 5/5 | A better |
| v1 vs v2 | 12 | -1.728 | [-2.200, -1.104] | 0.000 | 5/5 | A better |
| v1 vs v2 | 24 | -2.504 | [-3.033, -1.994] | 0.000 | 5/5 | A better |

Persistence MAE: 1 h 7.026, 3 h 9.342, 6 h 10.821, 12 h 11.311, 24 h 10.298
