# Lucknow (sparse), validation

MAE in µg/m³, 5-seed ensembles on the same station-hours.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GRU-graph transformer | 14.746 | 17.470 | 19.493 | 20.057 | 20.813 |
| GINE-GRU with daily lag | 15.084 | 17.880 | 19.579 | 20.376 | 22.514 |
| LightGBM | 14.419 | 17.023 | 19.077 | 19.738 | 21.325 |
| DCRNN | 15.098 | 18.097 | 20.025 | 20.299 | 21.693 |
| Graph WaveNet | 14.875 | 17.910 | 19.965 | 20.681 | 21.579 |
| Ridge | 17.071 | 20.814 | 22.845 | 22.830 | 22.594 |
| Persistence | 18.673 | 24.091 | 27.782 | 28.430 | 26.788 |

Station-hours: 26331, 26066, 25787, 25460, 25113

| A vs B (A − B) | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| GINE-GRU with daily lag vs GRU-graph transformer (primary) | +0.338 [+0.213, +0.503] p=0.000 0/5 B better | +0.410 [+0.181, +0.626] p=0.004 0/5 B better | +0.086 [-0.285, +0.402] p=0.622 0/5 inconclusive | +0.319 [-0.025, +0.674] p=0.146 0/5 inconclusive | +1.701 [+1.260, +2.207] p=0.000 0/5 B better |
| GRU-graph transformer vs LightGBM | +0.326 [+0.188, +0.436] p=0.001 0/5 B better | +0.447 [+0.282, +0.608] p=0.000 0/5 B better | +0.416 [+0.185, +0.698] p=0.003 0/5 B better | +0.319 [+0.013, +0.642] p=0.076 0/5 inconclusive | -0.512 [-0.972, -0.069] p=0.076 3/5 inconclusive |
| GRU-graph transformer vs Ridge | -2.325 [-2.764, -1.927] p=0.000 5/5 A better | -3.344 [-4.064, -2.710] p=0.000 5/5 A better | -3.352 [-4.138, -2.589] p=0.000 5/5 A better | -2.773 [-3.308, -2.243] p=0.000 5/5 A better | -1.782 [-2.258, -1.322] p=0.000 5/5 A better |
| GRU-graph transformer vs DCRNN | -0.352 [-0.577, -0.174] p=0.005 3/5 inconclusive | -0.627 [-0.905, -0.376] p=0.000 5/5 A better | -0.532 [-0.895, -0.115] p=0.026 5/5 A better | -0.241 [-0.702, +0.269] p=0.316 2/5 inconclusive | -0.880 [-1.186, -0.599] p=0.000 5/5 A better |
| GRU-graph transformer vs Graph WaveNet | -0.129 [-0.336, +0.026] p=0.171 0/5 inconclusive | -0.440 [-0.696, -0.235] p=0.005 4/5 inconclusive | -0.472 [-0.729, -0.199] p=0.007 5/5 A better | -0.624 [-0.982, -0.227] p=0.007 4/5 inconclusive | -0.766 [-1.074, -0.485] p=0.000 5/5 A better |
| GINE-GRU with daily lag vs LightGBM | +0.665 [+0.513, +0.834] p=0.000 0/5 B better | +0.857 [+0.667, +1.032] p=0.000 0/5 B better | +0.502 [+0.268, +0.722] p=0.001 0/5 B better | +0.638 [+0.346, +0.913] p=0.001 0/5 B better | +1.189 [+0.828, +1.593] p=0.000 0/5 B better |
| GINE-GRU with daily lag vs Ridge | -1.987 [-2.365, -1.630] p=0.000 5/5 A better | -2.935 [-3.597, -2.369] p=0.000 5/5 A better | -3.266 [-4.051, -2.563] p=0.000 5/5 A better | -2.454 [-2.886, -1.996] p=0.000 5/5 A better | -0.081 [-0.419, +0.351] p=0.684 2/5 inconclusive |
| GINE-GRU with daily lag vs DCRNN | -0.014 [-0.237, +0.199] p=1.000 1/5 inconclusive | -0.218 [-0.428, -0.039] p=0.134 2/5 inconclusive | -0.446 [-0.699, -0.192] p=0.009 4/5 inconclusive | +0.077 [-0.186, +0.390] p=1.000 0/5 inconclusive | +0.820 [+0.312, +1.382] p=0.013 0/5 B better |
| GINE-GRU with daily lag vs Graph WaveNet | +0.209 [-0.016, +0.428] p=0.182 0/5 inconclusive | -0.030 [-0.306, +0.188] p=0.820 1/5 inconclusive | -0.386 [-0.624, -0.160] p=0.012 3/5 inconclusive | -0.305 [-0.567, -0.020] p=0.182 2/5 inconclusive | +0.935 [+0.389, +1.520] p=0.013 0/5 B better |
