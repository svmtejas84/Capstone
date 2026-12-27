# Lucknow (sparse), test

MAE in µg/m³, 5-seed ensembles on the same station-hours.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GRU-graph transformer | 11.420 | 14.103 | 15.796 | 16.748 | 17.825 |
| GINE-GRU with daily lag | 11.577 | 14.173 | 15.655 | 16.857 | 17.058 |
| LightGBM | 11.014 | 13.316 | 14.790 | 15.947 | 16.935 |
| DCRNN | 11.548 | 14.330 | 16.160 | 17.049 | 17.912 |
| Graph WaveNet | 11.564 | 14.210 | 15.947 | 17.358 | 18.243 |
| Ridge | 12.540 | 15.631 | 17.288 | 17.815 | 17.489 |
| Persistence | 13.094 | 17.287 | 20.279 | 22.181 | 20.216 |

Station-hours: 24894, 24894, 24894, 24894, 24894

| A vs B (A − B) | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GINE-GRU with daily lag vs GRU-graph transformer (primary) | +0.157 [+0.036, +0.293] p=0.061 0/5 inconclusive | +0.070 [-0.071, +0.263] p=1.000 0/5 inconclusive | -0.141 [-0.491, +0.205] p=1.000 2/5 inconclusive | +0.109 [-0.420, +0.577] p=1.000 0/5 inconclusive | -0.767 [-1.252, -0.307] p=0.003 5/5 A better |
| GRU-graph transformer vs LightGBM | +0.406 [+0.249, +0.611] p=0.000 0/5 B better | +0.787 [+0.466, +1.168] p=0.000 0/5 B better | +1.005 [+0.464, +1.612] p=0.000 0/5 B better | +0.801 [+0.344, +1.243] p=0.001 0/5 B better | +0.890 [+0.240, +1.570] p=0.004 0/5 B better |
| GRU-graph transformer vs Ridge | -1.120 [-1.358, -0.826] p=0.000 5/5 A better | -1.528 [-1.930, -1.038] p=0.000 5/5 A better | -1.493 [-2.042, -0.827] p=0.000 5/5 A better | -1.067 [-1.586, -0.536] p=0.001 5/5 A better | +0.336 [-0.216, +0.868] p=0.177 0/5 inconclusive |
| GRU-graph transformer vs DCRNN | -0.128 [-0.249, -0.021] p=0.144 1/5 inconclusive | -0.228 [-0.480, -0.000] p=0.261 4/5 inconclusive | -0.365 [-0.741, -0.010] p=0.232 3/5 inconclusive | -0.301 [-0.874, +0.243] p=0.548 3/5 inconclusive | -0.087 [-0.757, +0.466] p=0.769 2/5 inconclusive |
| GRU-graph transformer vs Graph WaveNet | -0.144 [-0.261, -0.028] p=0.053 1/5 inconclusive | -0.108 [-0.310, +0.091] p=0.601 0/5 inconclusive | -0.151 [-0.512, +0.227] p=0.601 2/5 inconclusive | -0.610 [-1.195, -0.054] p=0.178 5/5 inconclusive | -0.418 [-0.995, +0.059] p=0.288 4/5 inconclusive |
| GINE-GRU with daily lag vs LightGBM | +0.563 [+0.371, +0.817] p=0.000 0/5 B better | +0.857 [+0.592, +1.240] p=0.000 0/5 B better | +0.864 [+0.545, +1.242] p=0.000 0/5 B better | +0.911 [+0.541, +1.216] p=0.000 0/5 B better | +0.123 [-0.256, +0.542] p=0.525 0/5 inconclusive |
| GINE-GRU with daily lag vs Ridge | -0.962 [-1.189, -0.676] p=0.000 5/5 A better | -1.458 [-1.832, -0.947] p=0.000 5/5 A better | -1.634 [-2.101, -1.101] p=0.000 5/5 A better | -0.958 [-1.534, -0.414] p=0.019 5/5 A better | -0.431 [-0.809, -0.058] p=0.035 5/5 A better |
| GINE-GRU with daily lag vs DCRNN | +0.029 [-0.069, +0.127] p=0.545 0/5 inconclusive | -0.157 [-0.301, +0.018] p=0.072 1/5 inconclusive | -0.506 [-0.728, -0.317] p=0.000 3/5 inconclusive | -0.191 [-0.496, +0.011] p=0.340 1/5 inconclusive | -0.854 [-1.256, -0.557] p=0.000 5/5 A better |
| GINE-GRU with daily lag vs Graph WaveNet | +0.014 [-0.075, +0.115] p=1.000 0/5 inconclusive | -0.038 [-0.176, +0.145] p=1.000 1/5 inconclusive | -0.292 [-0.478, -0.104] p=0.012 3/5 inconclusive | -0.500 [-0.844, -0.247] p=0.012 4/5 inconclusive | -1.185 [-1.663, -0.759] p=0.000 5/5 A better |
