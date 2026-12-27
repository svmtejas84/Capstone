# Nagoya (rich), validation

MAE in µg/m³, 5-seed ensembles on the same station-hours.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GRU-graph transformer | 2.154 | 2.680 | 3.201 | 3.659 | 4.263 |
| GINE-GRU with daily lag | 2.517 | 3.010 | 3.428 | 3.840 | 4.327 |
| LightGBM | 2.283 | 2.811 | 3.312 | 3.786 | 4.320 |
| DCRNN | 2.334 | 2.896 | 3.342 | 3.810 | 4.365 |
| Graph WaveNet | 2.255 | 2.817 | 3.364 | 3.806 | 4.411 |
| Ridge | 2.872 | 3.421 | 3.895 | 4.251 | 4.604 |
| Persistence | 2.778 | 3.539 | 4.227 | 4.846 | 5.348 |

Station-hours: 247159, 246209, 245279, 244914, 254083

| A vs B (A − B) | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GRU-graph transformer vs GINE-GRU with daily lag (primary) | -0.362 [-0.442, -0.272] p=0.000 5/5 A better | -0.330 [-0.399, -0.262] p=0.000 5/5 A better | -0.227 [-0.278, -0.173] p=0.000 5/5 A better | -0.181 [-0.234, -0.129] p=0.000 5/5 A better | -0.064 [-0.131, -0.010] p=0.081 3/5 inconclusive |
| GRU-graph transformer vs LightGBM | -0.128 [-0.212, -0.067] p=0.000 5/5 A better | -0.130 [-0.266, -0.039] p=0.002 5/5 A better | -0.111 [-0.259, +0.005] p=0.141 4/5 inconclusive | -0.128 [-0.230, -0.036] p=0.038 5/5 A better | -0.057 [-0.176, +0.024] p=0.336 3/5 inconclusive |
| GRU-graph transformer vs Ridge | -0.717 [-0.861, -0.523] p=0.000 5/5 A better | -0.741 [-0.867, -0.575] p=0.000 5/5 A better | -0.694 [-0.806, -0.543] p=0.000 5/5 A better | -0.593 [-0.721, -0.418] p=0.000 5/5 A better | -0.341 [-0.456, -0.230] p=0.000 5/5 A better |
| GRU-graph transformer vs DCRNN | -0.179 [-0.234, -0.123] p=0.000 5/5 A better | -0.215 [-0.269, -0.154] p=0.000 5/5 A better | -0.141 [-0.179, -0.083] p=0.000 5/5 A better | -0.151 [-0.207, -0.075] p=0.001 5/5 A better | -0.102 [-0.159, -0.062] p=0.001 4/5 inconclusive |
| GRU-graph transformer vs Graph WaveNet | -0.101 [-0.129, -0.078] p=0.000 5/5 A better | -0.137 [-0.181, -0.099] p=0.000 5/5 A better | -0.163 [-0.222, -0.083] p=0.000 5/5 A better | -0.147 [-0.207, -0.065] p=0.005 5/5 A better | -0.149 [-0.211, -0.048] p=0.009 5/5 A better |
| GINE-GRU with daily lag vs LightGBM | +0.234 [+0.197, +0.248] p=0.000 0/5 B better | +0.200 [+0.121, +0.241] p=0.000 0/5 B better | +0.116 [-0.003, +0.205] p=0.040 0/5 inconclusive | +0.054 [-0.032, +0.135] p=0.408 0/5 inconclusive | +0.007 [-0.096, +0.089] p=0.894 0/5 inconclusive |
| GINE-GRU with daily lag vs Ridge | -0.355 [-0.425, -0.241] p=0.000 5/5 A better | -0.411 [-0.485, -0.298] p=0.000 5/5 A better | -0.467 [-0.563, -0.338] p=0.000 5/5 A better | -0.411 [-0.528, -0.253] p=0.000 5/5 A better | -0.277 [-0.358, -0.178] p=0.000 5/5 A better |
| GINE-GRU with daily lag vs DCRNN | +0.183 [+0.143, +0.213] p=0.000 0/5 B better | +0.115 [+0.092, +0.145] p=0.000 0/5 B better | +0.086 [+0.055, +0.136] p=0.001 0/5 B better | +0.030 [-0.004, +0.088] p=0.323 0/5 inconclusive | -0.038 [-0.088, +0.006] p=0.323 2/5 inconclusive |
| GINE-GRU with daily lag vs Graph WaveNet | +0.262 [+0.192, +0.317] p=0.000 0/5 B better | +0.193 [+0.146, +0.235] p=0.000 0/5 B better | +0.064 [+0.020, +0.130] p=0.184 0/5 inconclusive | +0.034 [-0.010, +0.104] p=0.372 0/5 inconclusive | -0.084 [-0.133, +0.006] p=0.184 5/5 inconclusive |
