# Tokyo (rich), test

MAE in µg/m³, 5-seed ensembles on the same station-hours.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GRU-graph transformer | 1.880 | 2.302 | 2.778 | 3.232 | 3.625 |
| GINE-GRU with daily lag | 2.198 | 2.585 | 2.902 | 3.358 | 3.642 |
| LightGBM | 1.906 | 2.319 | 2.679 | 3.140 | 3.498 |
| DCRNN | 1.953 | 2.432 | 2.771 | 3.408 | 3.731 |
| Graph WaveNet | 1.942 | 2.382 | 2.801 | 3.255 | 3.729 |
| Ridge | 3.095 | 2.891 | 3.776 | 3.499 | 3.653 |
| Persistence | 2.262 | 2.870 | 3.420 | 3.997 | 4.418 |

Station-hours: 259844, 259844, 259844, 259844, 259844

| A vs B (A − B) | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GRU-graph transformer vs GINE-GRU with daily lag (primary) | -0.318 [-0.368, -0.268] p=0.000 5/5 A better | -0.283 [-0.355, -0.216] p=0.000 5/5 A better | -0.124 [-0.161, -0.084] p=0.000 5/5 A better | -0.126 [-0.167, -0.085] p=0.000 5/5 A better | -0.017 [-0.086, +0.049] p=0.676 2/5 inconclusive |
| GRU-graph transformer vs LightGBM | -0.027 [-0.036, -0.013] p=0.001 3/5 inconclusive | -0.017 [-0.039, +0.010] p=0.262 0/5 inconclusive | +0.098 [+0.060, +0.145] p=0.000 0/5 B better | +0.092 [+0.038, +0.152] p=0.010 0/5 B better | +0.128 [+0.039, +0.216] p=0.023 0/5 B better |
| GRU-graph transformer vs Ridge | -1.215 [-1.594, -0.895] p=0.000 5/5 A better | -0.588 [-0.699, -0.483] p=0.000 5/5 A better | -0.998 [-1.325, -0.720] p=0.000 5/5 A better | -0.267 [-0.404, -0.133] p=0.001 5/5 A better | -0.027 [-0.152, +0.111] p=0.684 2/5 inconclusive |
| GRU-graph transformer vs DCRNN | -0.073 [-0.088, -0.055] p=0.000 5/5 A better | -0.130 [-0.176, -0.090] p=0.000 5/5 A better | +0.007 [-0.022, +0.042] p=0.719 1/5 inconclusive | -0.176 [-0.237, -0.121] p=0.000 5/5 A better | -0.106 [-0.173, -0.037] p=0.005 5/5 A better |
| GRU-graph transformer vs Graph WaveNet | -0.062 [-0.079, -0.044] p=0.000 5/5 A better | -0.080 [-0.108, -0.057] p=0.000 5/5 A better | -0.023 [-0.054, +0.013] p=0.470 1/5 inconclusive | -0.023 [-0.066, +0.023] p=0.470 1/5 inconclusive | -0.104 [-0.197, -0.024] p=0.097 5/5 inconclusive |
| GINE-GRU with daily lag vs LightGBM | +0.292 [+0.244, +0.346] p=0.000 0/5 B better | +0.266 [+0.199, +0.347] p=0.000 0/5 B better | +0.222 [+0.172, +0.274] p=0.000 0/5 B better | +0.218 [+0.151, +0.290] p=0.000 0/5 B better | +0.145 [+0.047, +0.249] p=0.012 0/5 B better |
| GINE-GRU with daily lag vs Ridge | -0.897 [-1.247, -0.609] p=0.000 5/5 A better | -0.305 [-0.379, -0.232] p=0.000 5/5 A better | -0.875 [-1.177, -0.618] p=0.000 5/5 A better | -0.141 [-0.268, -0.016] p=0.092 5/5 inconclusive | -0.010 [-0.114, +0.116] p=0.854 1/5 inconclusive |
| GINE-GRU with daily lag vs DCRNN | +0.245 [+0.206, +0.288] p=0.000 0/5 B better | +0.153 [+0.109, +0.194] p=0.000 0/5 B better | +0.131 [+0.094, +0.170] p=0.000 0/5 B better | -0.050 [-0.099, -0.008] p=0.015 3/5 inconclusive | -0.089 [-0.135, -0.034] p=0.005 5/5 A better |
| GINE-GRU with daily lag vs Graph WaveNet | +0.256 [+0.213, +0.298] p=0.000 0/5 B better | +0.203 [+0.141, +0.265] p=0.000 0/5 B better | +0.101 [+0.061, +0.143] p=0.001 0/5 B better | +0.103 [+0.057, +0.154] p=0.002 0/5 B better | -0.087 [-0.169, -0.017] p=0.055 5/5 inconclusive |
