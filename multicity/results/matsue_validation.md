# Matsue (sparse), validation

MAE in µg/m³, 5-seed ensembles on the same station-hours.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GRU-graph transformer | 1.768 | 2.233 | 2.570 | 2.957 | 3.425 |
| GINE-GRU with daily lag | 1.930 | 2.395 | 2.727 | 3.028 | 3.439 |
| LightGBM | 1.806 | 2.260 | 2.648 | 3.014 | 3.469 |
| DCRNN | 1.890 | 2.347 | 2.688 | 3.171 | 3.472 |
| Graph WaveNet | 1.809 | 2.289 | 2.671 | 3.014 | 3.492 |
| Ridge | 2.254 | 2.682 | 3.066 | 3.334 | 3.603 |
| Persistence | 2.082 | 2.706 | 3.373 | 3.955 | 4.479 |

Station-hours: 25934, 25892, 25832, 25785, 26812

| A vs B (A − B) | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GINE-GRU with daily lag vs GRU-graph transformer (primary) | +0.162 [+0.120, +0.182] p=0.000 0/5 B better | +0.161 [+0.113, +0.195] p=0.000 0/5 B better | +0.156 [+0.096, +0.217] p=0.000 0/5 B better | +0.071 [+0.011, +0.112] p=0.018 0/5 B better | +0.014 [-0.040, +0.056] p=0.610 0/5 inconclusive |
| GRU-graph transformer vs LightGBM | -0.038 [-0.053, -0.013] p=0.008 4/5 inconclusive | -0.027 [-0.049, +0.005] p=0.236 3/5 inconclusive | -0.077 [-0.118, -0.028] p=0.016 4/5 inconclusive | -0.056 [-0.091, +0.013] p=0.236 4/5 inconclusive | -0.044 [-0.105, +0.056] p=0.409 4/5 inconclusive |
| GRU-graph transformer vs Ridge | -0.486 [-0.585, -0.316] p=0.000 5/5 A better | -0.449 [-0.559, -0.287] p=0.000 5/5 A better | -0.496 [-0.629, -0.328] p=0.000 5/5 A better | -0.377 [-0.455, -0.237] p=0.000 5/5 A better | -0.178 [-0.235, -0.080] p=0.000 5/5 A better |
| GRU-graph transformer vs DCRNN | -0.122 [-0.139, -0.087] p=0.000 5/5 A better | -0.114 [-0.141, -0.071] p=0.000 5/5 A better | -0.118 [-0.159, -0.071] p=0.000 4/5 inconclusive | -0.214 [-0.244, -0.179] p=0.000 5/5 A better | -0.047 [-0.081, -0.008] p=0.025 4/5 inconclusive |
| GRU-graph transformer vs Graph WaveNet | -0.041 [-0.052, -0.020] p=0.001 4/5 inconclusive | -0.056 [-0.078, -0.022] p=0.001 5/5 A better | -0.100 [-0.139, -0.054] p=0.000 4/5 inconclusive | -0.057 [-0.105, +0.011] p=0.099 4/5 inconclusive | -0.067 [-0.132, -0.010] p=0.099 5/5 inconclusive |
| GINE-GRU with daily lag vs LightGBM | +0.124 [+0.095, +0.143] p=0.000 0/5 B better | +0.135 [+0.093, +0.169] p=0.000 0/5 B better | +0.079 [+0.019, +0.141] p=0.075 0/5 inconclusive | +0.014 [-0.049, +0.090] p=1.000 0/5 inconclusive | -0.031 [-0.112, +0.079] p=1.000 3/5 inconclusive |
| GINE-GRU with daily lag vs Ridge | -0.324 [-0.411, -0.187] p=0.000 5/5 A better | -0.288 [-0.377, -0.161] p=0.000 5/5 A better | -0.339 [-0.434, -0.207] p=0.000 5/5 A better | -0.306 [-0.388, -0.178] p=0.000 5/5 A better | -0.164 [-0.213, -0.079] p=0.000 5/5 A better |
| GINE-GRU with daily lag vs DCRNN | +0.040 [+0.022, +0.051] p=0.000 0/5 B better | +0.048 [+0.020, +0.070] p=0.010 0/5 B better | +0.039 [+0.007, +0.071] p=0.098 0/5 inconclusive | -0.143 [-0.196, -0.097] p=0.000 5/5 A better | -0.033 [-0.067, -0.004] p=0.098 3/5 inconclusive |
| GINE-GRU with daily lag vs Graph WaveNet | +0.121 [+0.089, +0.141] p=0.000 0/5 B better | +0.106 [+0.071, +0.130] p=0.000 0/5 B better | +0.056 [+0.015, +0.098] p=0.035 0/5 B better | +0.014 [-0.042, +0.074] p=0.672 0/5 inconclusive | -0.053 [-0.110, -0.005] p=0.105 5/5 inconclusive |
