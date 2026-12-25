# Stage 0: does the wind help ST-PIGNN v2? London 2025 validation

Difference = real v2 minus the control; negative means the real wind and map are better. Five-seed ensembles, 7-day block bootstrap CI, sign-flip p with Holm over the three horizons.

**Pass mark (1 h, against shuffled wind and swapped map): FAILED**

| Version | 1 h | 3 h | 6 h |
|---|---|---|---|
| real | 1.9714 | 2.5277 | 3.1418 |
| shuffled_wind | 1.9779 | 2.5421 | 3.1334 |
| swapped_map | 1.9805 | 2.5465 | 3.1452 |
| distance_only | 1.9789 | 2.5411 | 3.1255 |
| no_transport | 1.9795 | 2.5390 | 3.1216 |
| self_only | 2.0411 | 2.6006 | 3.1342 |
| raw_metres | 2.0419 | 2.5898 | 3.1304 |
| no_embedding | 1.9888 | 2.5524 | 3.1768 |

| Control | Horizon | Difference | 95% CI | Holm p | Matched seeds better | Gain | Passes |
|---|---|---|---|---|---|---|---|
| shuffled_wind | 1 h | -0.0065 | [-0.0120, -0.0020] | 0.0492 | 3/5 | +0.33% | no |
| shuffled_wind | 3 h | -0.0144 | [-0.0278, +0.0003] | 0.0768 | 4/5 | +0.57% | no |
| shuffled_wind | 6 h | +0.0084 | [-0.0097, +0.0233] | 0.2851 | 2/5 | -0.27% | no |
| swapped_map | 1 h | -0.0092 | [-0.0152, -0.0039] | 0.0027 | 3/5 | +0.46% | no |
| swapped_map | 3 h | -0.0189 | [-0.0307, -0.0078] | 0.0027 | 2/5 | +0.74% | no |
| swapped_map | 6 h | -0.0034 | [-0.0238, +0.0142] | 0.7520 | 2/5 | +0.11% | no |
| distance_only | 1 h | -0.0075 | [-0.0146, -0.0021] | 0.0672 | 4/5 | +0.38% | no |
| distance_only | 3 h | -0.0134 | [-0.0289, -0.0005] | 0.1168 | 4/5 | +0.53% | no |
| distance_only | 6 h | +0.0163 | [-0.0109, +0.0435] | 0.2907 | 3/5 | -0.52% | no |
| no_transport | 1 h | -0.0082 | [-0.0143, -0.0017] | 0.0363 | 3/5 | +0.41% | no |
| no_transport | 3 h | -0.0113 | [-0.0225, +0.0002] | 0.1096 | 2/5 | +0.45% | no |
| no_transport | 6 h | +0.0203 | [-0.0200, +0.0559] | 0.3265 | 3/5 | -0.65% | no |
| self_only | 1 h | -0.0697 | [-0.0876, -0.0552] | 0.0003 | 5/5 | +3.42% | yes |
| self_only | 3 h | -0.0729 | [-0.1048, -0.0456] | 0.0003 | 5/5 | +2.80% | yes |
| self_only | 6 h | +0.0076 | [-0.0301, +0.0481] | 0.6706 | 1/5 | -0.24% | no |
| raw_metres | 1 h | -0.0705 | [-0.0870, -0.0566] | 0.0003 | 5/5 | +3.45% | yes |
| raw_metres | 3 h | -0.0621 | [-0.0916, -0.0356] | 0.0003 | 5/5 | +2.40% | yes |
| raw_metres | 6 h | +0.0114 | [-0.0316, +0.0546] | 0.6065 | 1/5 | -0.36% | no |
| no_embedding | 1 h | -0.0174 | [-0.0251, -0.0104] | 0.0003 | 4/5 | +0.88% | yes |
| no_embedding | 3 h | -0.0247 | [-0.0439, -0.0073] | 0.0168 | 3/5 | +0.97% | no |
| no_embedding | 6 h | -0.0350 | [-0.1048, +0.0106] | 0.3185 | 5/5 | +1.10% | no |
