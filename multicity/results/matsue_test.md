# Matsue (sparse), test

MAE in µg/m³, 5-seed ensembles on the same station-hours.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GRU-graph transformer | 1.716 | 2.033 | 2.379 | 2.808 | 3.075 |
| GINE-GRU with daily lag | 1.974 | 2.315 | 2.624 | 2.929 | 3.112 |
| LightGBM | 1.705 | 2.032 | 2.351 | 2.767 | 3.211 |
| DCRNN | 1.854 | 2.230 | 2.576 | 3.174 | 3.190 |
| Graph WaveNet | 1.726 | 2.095 | 2.490 | 2.833 | 3.111 |
| Ridge | 2.051 | 2.374 | 2.696 | 3.011 | 3.201 |
| Persistence | 1.905 | 2.369 | 2.884 | 3.428 | 3.695 |

Station-hours: 25802, 25802, 25802, 25802, 25802

| A vs B (A − B) | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GINE-GRU with daily lag vs GRU-graph transformer (primary) | +0.258 [+0.207, +0.305] p=0.000 0/5 B better | +0.282 [+0.208, +0.347] p=0.000 0/5 B better | +0.245 [+0.188, +0.307] p=0.000 0/5 B better | +0.121 [+0.076, +0.169] p=0.000 0/5 B better | +0.037 [-0.017, +0.080] p=0.171 0/5 inconclusive |
| GRU-graph transformer vs LightGBM | +0.011 [-0.008, +0.032] p=0.593 0/5 inconclusive | +0.000 [-0.021, +0.027] p=0.996 0/5 inconclusive | +0.027 [-0.010, +0.065] p=0.536 0/5 inconclusive | +0.042 [-0.010, +0.094] p=0.536 0/5 inconclusive | -0.136 [-0.220, -0.042] p=0.048 5/5 A better |
| GRU-graph transformer vs Ridge | -0.335 [-0.452, -0.245] p=0.000 5/5 A better | -0.341 [-0.460, -0.244] p=0.000 5/5 A better | -0.318 [-0.451, -0.200] p=0.000 5/5 A better | -0.203 [-0.325, -0.086] p=0.011 5/5 A better | -0.127 [-0.220, -0.019] p=0.031 5/5 A better |
| GRU-graph transformer vs DCRNN | -0.138 [-0.174, -0.106] p=0.000 5/5 A better | -0.198 [-0.258, -0.133] p=0.000 5/5 A better | -0.197 [-0.258, -0.144] p=0.000 5/5 A better | -0.366 [-0.411, -0.318] p=0.000 5/5 A better | -0.115 [-0.141, -0.064] p=0.000 5/5 A better |
| GRU-graph transformer vs Graph WaveNet | -0.011 [-0.022, +0.001] p=0.215 0/5 inconclusive | -0.063 [-0.090, -0.030] p=0.003 5/5 A better | -0.112 [-0.163, -0.069] p=0.001 5/5 A better | -0.025 [-0.070, +0.022] p=0.290 2/5 inconclusive | -0.036 [-0.068, +0.012] p=0.215 2/5 inconclusive |
| GINE-GRU with daily lag vs LightGBM | +0.269 [+0.214, +0.317] p=0.000 0/5 B better | +0.282 [+0.217, +0.342] p=0.000 0/5 B better | +0.273 [+0.202, +0.339] p=0.000 0/5 B better | +0.162 [+0.094, +0.233] p=0.000 0/5 B better | -0.099 [-0.189, +0.003] p=0.057 5/5 inconclusive |
| GINE-GRU with daily lag vs Ridge | -0.077 [-0.177, -0.005] p=0.511 4/5 inconclusive | -0.059 [-0.153, +0.011] p=0.612 5/5 inconclusive | -0.072 [-0.174, +0.015] p=0.612 4/5 inconclusive | -0.082 [-0.187, +0.017] p=0.612 5/5 inconclusive | -0.090 [-0.190, +0.007] p=0.511 5/5 inconclusive |
| GINE-GRU with daily lag vs DCRNN | +0.120 [+0.084, +0.151] p=0.000 0/5 B better | +0.084 [+0.042, +0.116] p=0.001 0/5 B better | +0.048 [+0.013, +0.080] p=0.006 1/5 B better | -0.245 [-0.288, -0.199] p=0.000 5/5 A better | -0.078 [-0.114, -0.026] p=0.004 5/5 A better |
| GINE-GRU with daily lag vs Graph WaveNet | +0.247 [+0.201, +0.289] p=0.000 0/5 B better | +0.219 [+0.170, +0.264] p=0.000 0/5 B better | +0.134 [+0.094, +0.172] p=0.000 0/5 B better | +0.096 [+0.042, +0.151] p=0.003 0/5 B better | +0.001 [-0.041, +0.051] p=0.966 1/5 inconclusive |
