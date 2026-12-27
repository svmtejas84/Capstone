# Tokyo (rich), validation

MAE in µg/m³, 5-seed ensembles on the same station-hours.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GRU-graph transformer | 2.049 | 2.694 | 3.334 | 3.826 | 4.355 |
| GINE-GRU with daily lag | 2.368 | 2.953 | 3.482 | 3.894 | 4.377 |
| LightGBM | 2.229 | 2.896 | 3.444 | 3.909 | 4.393 |
| DCRNN | 2.157 | 2.880 | 3.424 | 3.964 | 4.410 |
| Graph WaveNet | 2.135 | 2.807 | 3.383 | 3.917 | 4.423 |
| Ridge | 2.739 | 3.440 | 4.003 | 4.369 | 4.710 |
| Persistence | 2.590 | 3.465 | 4.283 | 4.989 | 5.615 |

Station-hours: 252638, 251917, 251175, 250809, 260159

| A vs B (A − B) | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GRU-graph transformer vs GINE-GRU with daily lag (primary) | -0.319 [-0.368, -0.267] p=0.000 5/5 A better | -0.259 [-0.309, -0.203] p=0.000 5/5 A better | -0.148 [-0.181, -0.109] p=0.000 5/5 A better | -0.068 [-0.108, -0.027] p=0.002 4/5 inconclusive | -0.022 [-0.099, +0.057] p=0.572 1/5 inconclusive |
| GRU-graph transformer vs LightGBM | -0.180 [-0.306, -0.100] p=0.000 5/5 A better | -0.202 [-0.378, -0.092] p=0.000 5/5 A better | -0.109 [-0.268, +0.018] p=0.406 5/5 inconclusive | -0.083 [-0.187, -0.002] p=0.406 4/5 inconclusive | -0.038 [-0.170, +0.072] p=0.629 2/5 inconclusive |
| GRU-graph transformer vs Ridge | -0.690 [-0.866, -0.530] p=0.000 5/5 A better | -0.746 [-0.937, -0.558] p=0.000 5/5 A better | -0.669 [-0.886, -0.443] p=0.000 5/5 A better | -0.543 [-0.775, -0.300] p=0.000 5/5 A better | -0.355 [-0.568, -0.128] p=0.003 5/5 A better |
| GRU-graph transformer vs DCRNN | -0.108 [-0.125, -0.092] p=0.000 5/5 A better | -0.186 [-0.226, -0.137] p=0.000 5/5 A better | -0.090 [-0.131, -0.036] p=0.002 5/5 A better | -0.138 [-0.221, -0.060] p=0.006 5/5 A better | -0.055 [-0.148, +0.033] p=0.262 3/5 inconclusive |
| GRU-graph transformer vs Graph WaveNet | -0.085 [-0.101, -0.069] p=0.000 5/5 A better | -0.113 [-0.154, -0.075] p=0.000 5/5 A better | -0.048 [-0.082, +0.001] p=0.123 3/5 inconclusive | -0.091 [-0.153, -0.037] p=0.011 4/5 inconclusive | -0.068 [-0.173, +0.045] p=0.217 3/5 inconclusive |
| GINE-GRU with daily lag vs LightGBM | +0.139 [+0.046, +0.207] p=0.002 0/5 B better | +0.057 [-0.100, +0.166] p=1.000 0/5 inconclusive | +0.039 [-0.116, +0.161] p=1.000 0/5 inconclusive | -0.015 [-0.118, +0.068] p=1.000 0/5 inconclusive | -0.016 [-0.143, +0.085] p=1.000 2/5 inconclusive |
| GINE-GRU with daily lag vs Ridge | -0.371 [-0.508, -0.251] p=0.000 5/5 A better | -0.487 [-0.662, -0.323] p=0.000 5/5 A better | -0.521 [-0.739, -0.300] p=0.000 5/5 A better | -0.475 [-0.702, -0.236] p=0.000 5/5 A better | -0.333 [-0.554, -0.115] p=0.001 5/5 A better |
| GINE-GRU with daily lag vs DCRNN | +0.211 [+0.166, +0.254] p=0.000 0/5 B better | +0.073 [+0.021, +0.126] p=0.021 0/5 B better | +0.058 [+0.006, +0.115] p=0.077 0/5 inconclusive | -0.070 [-0.142, +0.002] p=0.164 5/5 inconclusive | -0.033 [-0.089, +0.018] p=0.353 3/5 inconclusive |
| GINE-GRU with daily lag vs Graph WaveNet | +0.233 [+0.191, +0.276] p=0.000 0/5 B better | +0.146 [+0.089, +0.193] p=0.000 0/5 B better | +0.100 [+0.049, +0.154] p=0.001 0/5 B better | -0.023 [-0.082, +0.031] p=0.543 0/5 inconclusive | -0.046 [-0.121, +0.031] p=0.543 3/5 inconclusive |
