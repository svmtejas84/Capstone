# Nagoya (rich), test

MAE in µg/m³, 5-seed ensembles on the same station-hours.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GRU-graph transformer | 2.003 | 2.343 | 2.737 | 3.110 | 3.443 |
| GINE-GRU with daily lag | 2.469 | 2.772 | 3.066 | 3.473 | 3.453 |
| LightGBM | 2.034 | 2.386 | 2.716 | 3.121 | 3.422 |
| DCRNN | 2.093 | 2.495 | 2.845 | 3.196 | 3.494 |
| Graph WaveNet | 2.085 | 2.482 | 2.807 | 3.147 | 3.538 |
| Ridge | 2.614 | 2.767 | 3.091 | 3.399 | 3.507 |
| Persistence | 2.424 | 3.004 | 3.519 | 4.029 | 4.331 |

Station-hours: 259367, 259367, 259367, 259367, 259367

| A vs B (A − B) | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GRU-graph transformer vs GINE-GRU with daily lag (primary) | -0.465 [-0.520, -0.415] p=0.000 5/5 A better | -0.429 [-0.491, -0.371] p=0.000 5/5 A better | -0.329 [-0.392, -0.267] p=0.000 5/5 A better | -0.363 [-0.463, -0.266] p=0.000 5/5 A better | -0.011 [-0.089, +0.058] p=0.781 0/5 inconclusive |
| GRU-graph transformer vs LightGBM | -0.031 [-0.041, -0.020] p=0.000 3/5 inconclusive | -0.044 [-0.062, -0.025] p=0.000 2/5 inconclusive | +0.021 [-0.007, +0.049] p=0.459 0/5 inconclusive | -0.011 [-0.069, +0.053] p=1.000 1/5 inconclusive | +0.020 [-0.046, +0.107] p=1.000 0/5 inconclusive |
| GRU-graph transformer vs Ridge | -0.610 [-0.696, -0.538] p=0.000 5/5 A better | -0.424 [-0.510, -0.350] p=0.000 5/5 A better | -0.355 [-0.450, -0.265] p=0.000 5/5 A better | -0.289 [-0.409, -0.166] p=0.000 5/5 A better | -0.064 [-0.170, +0.061] p=0.341 3/5 inconclusive |
| GRU-graph transformer vs DCRNN | -0.090 [-0.102, -0.079] p=0.000 5/5 A better | -0.153 [-0.182, -0.125] p=0.000 5/5 A better | -0.108 [-0.143, -0.077] p=0.000 5/5 A better | -0.086 [-0.146, -0.038] p=0.005 3/5 inconclusive | -0.052 [-0.096, -0.006] p=0.042 3/5 inconclusive |
| GRU-graph transformer vs Graph WaveNet | -0.082 [-0.093, -0.073] p=0.000 5/5 A better | -0.139 [-0.169, -0.112] p=0.000 5/5 A better | -0.070 [-0.103, -0.041] p=0.000 3/5 inconclusive | -0.038 [-0.094, +0.013] p=0.161 1/5 inconclusive | -0.095 [-0.168, -0.033] p=0.033 4/5 inconclusive |
| GINE-GRU with daily lag vs LightGBM | +0.435 [+0.383, +0.493] p=0.000 0/5 B better | +0.386 [+0.334, +0.442] p=0.000 0/5 B better | +0.349 [+0.288, +0.414] p=0.000 0/5 B better | +0.352 [+0.266, +0.459] p=0.000 0/5 B better | +0.031 [-0.041, +0.130] p=0.515 0/5 inconclusive |
| GINE-GRU with daily lag vs Ridge | -0.145 [-0.215, -0.077] p=0.003 5/5 A better | +0.005 [-0.068, +0.076] p=1.000 2/5 inconclusive | -0.026 [-0.116, +0.060] p=1.000 3/5 inconclusive | +0.075 [-0.046, +0.213] p=1.000 0/5 inconclusive | -0.054 [-0.134, +0.067] p=1.000 4/5 inconclusive |
| GINE-GRU with daily lag vs DCRNN | +0.375 [+0.327, +0.428] p=0.000 0/5 B better | +0.276 [+0.231, +0.329] p=0.000 0/5 B better | +0.220 [+0.173, +0.269] p=0.000 0/5 B better | +0.277 [+0.182, +0.366] p=0.000 0/5 B better | -0.041 [-0.104, +0.033] p=0.273 4/5 inconclusive |
| GINE-GRU with daily lag vs Graph WaveNet | +0.384 [+0.337, +0.434] p=0.000 0/5 B better | +0.290 [+0.244, +0.344] p=0.000 0/5 B better | +0.258 [+0.208, +0.311] p=0.000 0/5 B better | +0.326 [+0.242, +0.412] p=0.000 0/5 B better | -0.085 [-0.155, -0.017] p=0.030 4/5 inconclusive |
