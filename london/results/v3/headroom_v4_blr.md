# ST-PIGNN v3 headroom, protocol v4_blr, validation (development only)

MAE (µg/m³) of 5-seed ensembles on common station-hours. Fusion weights are cross-fitted over 8 blocks.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| tree | 7.148 | 8.441 | 9.264 | 9.903 | 10.382 |
| lightgbm | 7.273 | 8.685 | 9.571 | 10.146 | 10.652 |
| v2 | 9.393 | 11.139 | 12.711 | 14.101 | 12.521 |
| attention | 8.545 | 10.836 | 12.425 | 13.897 | 11.623 |
| departure_net | 7.516 | 9.097 | 9.866 | 10.658 | 10.585 |
| v2_no_embedding | 7.684 | 9.557 | 10.806 | 11.698 | 10.945 |
| static: tree + v2 | 7.148 | 8.441 | 9.264 | 9.908 | 10.406 |
| gated: tree + v2 | 7.157 | 8.441 | 9.268 | 9.880 | 10.419 |
| static: tree + attention | 7.154 | 8.441 | 9.264 | 9.930 | 10.414 |
| gated: tree + attention | 7.162 | 8.468 | 9.339 | 9.885 | 10.438 |
| static: tree + departure_net | 7.129 | 8.420 | 9.177 | 9.753 | 10.343 |
| gated: tree + departure_net | 7.121 | 8.426 | 9.137 | 9.746 | 10.340 |
| static: tree + v2_no_embedding | 7.149 | 8.441 | 9.264 | 9.885 | 10.381 |
| gated: tree + v2_no_embedding | 7.149 | 8.444 | 9.265 | 9.899 | 10.412 |
| static: tree + mean(v2, attention) | 7.148 | 8.441 | 9.264 | 9.928 | 10.399 |

## Contrasts (A − B; negative = A better)

| A vs B | h | Difference | 95% CI | Holm p | Matched seeds | Gain |
|---|---|---|---|---|---|---|
| static: tree + v2 vs tree | 1 | +0.0000 | [+0.0000, +0.0000] | 1.0000 | 0/5 | -0.00% |
| static: tree + v2 vs tree | 3 | +0.0000 | [+0.0000, +0.0000] | 1.0000 | 0/5 | -0.00% |
| static: tree + v2 vs tree | 6 | +0.0000 | [+0.0000, +0.0000] | 1.0000 | 0/5 | -0.00% |
| static: tree + v2 vs tree | 12 | +0.0047 | [-0.0273, +0.0330] | 1.0000 | 0/5 | -0.05% |
| static: tree + v2 vs tree | 24 | +0.0240 | [-0.0009, +0.0550] | 0.5524 | 0/5 | -0.23% |
| static: tree + v2 vs static: tree + attention | 1 | -0.0054 | [-0.0109, -0.0006] | 0.2532 | 5/5 | +0.08% |
| static: tree + v2 vs static: tree + attention | 3 | +0.0000 | [+0.0000, +0.0000] | 1.0000 | 0/5 | -0.00% |
| static: tree + v2 vs static: tree + attention | 6 | +0.0000 | [+0.0000, +0.0000] | 1.0000 | 0/5 | -0.00% |
| static: tree + v2 vs static: tree + attention | 12 | -0.0228 | [-0.0427, -0.0082] | 0.0055 | 5/5 | +0.23% |
| static: tree + v2 vs static: tree + attention | 24 | -0.0078 | [-0.0484, +0.0287] | 1.0000 | 3/5 | +0.07% |
| gated: tree + v2 vs tree | 1 | +0.0083 | [+0.0009, +0.0156] | 0.1836 | 0/5 | -0.12% |
| gated: tree + v2 vs tree | 3 | +0.0009 | [-0.0043, +0.0062] | 0.7374 | 1/5 | -0.01% |
| gated: tree + v2 vs tree | 6 | +0.0046 | [-0.0036, +0.0137] | 0.6389 | 0/5 | -0.05% |
| gated: tree + v2 vs tree | 12 | -0.0229 | [-0.0591, +0.0039] | 0.2451 | 5/5 | +0.23% |
| gated: tree + v2 vs tree | 24 | +0.0367 | [+0.0107, +0.0670] | 0.0115 | 0/5 | -0.35% |
| gated: tree + v2 vs gated: tree + attention | 1 | -0.0054 | [-0.0284, +0.0139] | 1.0000 | 5/5 | +0.07% |
| gated: tree + v2 vs gated: tree + attention | 3 | -0.0270 | [-0.0537, -0.0022] | 0.2000 | 5/5 | +0.32% |
| gated: tree + v2 vs gated: tree + attention | 6 | -0.0708 | [-0.1262, -0.0112] | 0.1090 | 5/5 | +0.76% |
| gated: tree + v2 vs gated: tree + attention | 12 | -0.0051 | [-0.0218, +0.0084] | 1.0000 | 5/5 | +0.05% |
| gated: tree + v2 vs gated: tree + attention | 24 | -0.0190 | [-0.0917, +0.0335] | 1.0000 | 5/5 | +0.18% |
| gated: tree + v2 vs static: tree + v2 | 1 | +0.0083 | [+0.0009, +0.0156] | 0.1836 | 0/5 | -0.12% |
| gated: tree + v2 vs static: tree + v2 | 3 | +0.0009 | [-0.0043, +0.0062] | 0.7374 | 1/5 | -0.01% |
| gated: tree + v2 vs static: tree + v2 | 6 | +0.0046 | [-0.0036, +0.0137] | 0.6389 | 0/5 | -0.05% |
| gated: tree + v2 vs static: tree + v2 | 12 | -0.0276 | [-0.0457, -0.0125] | 0.0070 | 5/5 | +0.28% |
| gated: tree + v2 vs static: tree + v2 | 24 | +0.0128 | [+0.0000, +0.0249] | 0.3399 | 1/5 | -0.12% |
| static: tree + v2_no_embedding vs tree | 1 | +0.0009 | [-0.0012, +0.0030] | 1.0000 | 1/5 | -0.01% |
| static: tree + v2_no_embedding vs tree | 3 | +0.0000 | [+0.0000, +0.0000] | 1.0000 | 0/5 | -0.00% |
| static: tree + v2_no_embedding vs tree | 6 | +0.0000 | [+0.0000, +0.0000] | 1.0000 | 0/5 | -0.00% |
| static: tree + v2_no_embedding vs tree | 12 | -0.0185 | [-0.0502, +0.0106] | 0.8209 | 5/5 | +0.19% |
| static: tree + v2_no_embedding vs tree | 24 | -0.0004 | [-0.0327, +0.0341] | 1.0000 | 2/5 | +0.00% |
| static: tree + v2_no_embedding vs static: tree + attention | 1 | -0.0045 | [-0.0103, +0.0009] | 0.5999 | 5/5 | +0.06% |
| static: tree + v2_no_embedding vs static: tree + attention | 3 | +0.0000 | [+0.0000, +0.0000] | 1.0000 | 0/5 | -0.00% |
| static: tree + v2_no_embedding vs static: tree + attention | 6 | +0.0000 | [+0.0000, +0.0000] | 1.0000 | 0/5 | -0.00% |
| static: tree + v2_no_embedding vs static: tree + attention | 12 | -0.0459 | [-0.0639, -0.0311] | 0.0005 | 5/5 | +0.46% |
| static: tree + v2_no_embedding vs static: tree + attention | 24 | -0.0321 | [-0.0788, +0.0039] | 0.5999 | 5/5 | +0.31% |
| gated: tree + v2_no_embedding vs tree | 1 | +0.0011 | [-0.0166, +0.0169] | 1.0000 | 3/5 | -0.01% |
| gated: tree + v2_no_embedding vs tree | 3 | +0.0035 | [+0.0003, +0.0075] | 0.4300 | 0/5 | -0.04% |
| gated: tree + v2_no_embedding vs tree | 6 | +0.0012 | [-0.0080, +0.0133] | 1.0000 | 2/5 | -0.01% |
| gated: tree + v2_no_embedding vs tree | 12 | -0.0036 | [-0.0417, +0.0364] | 1.0000 | 2/5 | +0.04% |
| gated: tree + v2_no_embedding vs tree | 24 | +0.0301 | [-0.0227, +0.1031] | 1.0000 | 1/5 | -0.29% |
| gated: tree + v2_no_embedding vs gated: tree + attention | 1 | -0.0126 | [-0.0414, +0.0133] | 0.9158 | 5/5 | +0.18% |
| gated: tree + v2_no_embedding vs gated: tree + attention | 3 | -0.0244 | [-0.0520, +0.0024] | 0.4212 | 5/5 | +0.29% |
| gated: tree + v2_no_embedding vs gated: tree + attention | 6 | -0.0742 | [-0.1281, -0.0147] | 0.0865 | 5/5 | +0.79% |
| gated: tree + v2_no_embedding vs gated: tree + attention | 12 | +0.0143 | [-0.0092, +0.0389] | 0.9158 | 2/5 | -0.14% |
| gated: tree + v2_no_embedding vs gated: tree + attention | 24 | -0.0256 | [-0.0728, +0.0148] | 0.9158 | 3/5 | +0.25% |
| gated: tree + v2_no_embedding vs static: tree + v2_no_embedding | 1 | +0.0002 | [-0.0176, +0.0160] | 1.0000 | 3/5 | -0.00% |
| gated: tree + v2_no_embedding vs static: tree + v2_no_embedding | 3 | +0.0035 | [+0.0003, +0.0075] | 0.4300 | 0/5 | -0.04% |
| gated: tree + v2_no_embedding vs static: tree + v2_no_embedding | 6 | +0.0012 | [-0.0080, +0.0133] | 1.0000 | 2/5 | -0.01% |
| gated: tree + v2_no_embedding vs static: tree + v2_no_embedding | 12 | +0.0149 | [-0.0035, +0.0348] | 0.5948 | 0/5 | -0.15% |
| gated: tree + v2_no_embedding vs static: tree + v2_no_embedding | 24 | +0.0305 | [-0.0057, +0.0834] | 0.5639 | 0/5 | -0.29% |
| static: tree + departure_net vs tree | 1 | -0.0191 | [-0.0371, -0.0030] | 0.1228 | 5/5 | +0.27% |
| static: tree + departure_net vs tree | 3 | -0.0204 | [-0.0463, +0.0033] | 0.2026 | 5/5 | +0.24% |
| static: tree + departure_net vs tree | 6 | -0.0873 | [-0.1685, -0.0123] | 0.1416 | 5/5 | +0.94% |
| static: tree + departure_net vs tree | 12 | -0.1504 | [-0.2341, -0.0706] | 0.0090 | 5/5 | +1.52% |
| static: tree + departure_net vs tree | 24 | -0.0386 | [-0.1092, +0.0293] | 0.3054 | 5/5 | +0.37% |
| static: tree + departure_net vs static: tree + attention | 1 | -0.0245 | [-0.0451, -0.0062] | 0.0632 | 5/5 | +0.34% |
| static: tree + departure_net vs static: tree + attention | 3 | -0.0204 | [-0.0463, +0.0033] | 0.1740 | 5/5 | +0.24% |
| static: tree + departure_net vs static: tree + attention | 6 | -0.0873 | [-0.1685, -0.0123] | 0.1416 | 5/5 | +0.94% |
| static: tree + departure_net vs static: tree + attention | 12 | -0.1779 | [-0.2719, -0.0874] | 0.0075 | 5/5 | +1.79% |
| static: tree + departure_net vs static: tree + attention | 24 | -0.0704 | [-0.1575, -0.0008] | 0.1740 | 5/5 | +0.68% |
| gated: tree + departure_net vs tree | 1 | -0.0270 | [-0.0565, -0.0007] | 0.2384 | 5/5 | +0.38% |
| gated: tree + departure_net vs tree | 3 | -0.0146 | [-0.0679, +0.0275] | 0.4865 | 3/5 | +0.17% |
| gated: tree + departure_net vs tree | 6 | -0.1267 | [-0.2427, -0.0188] | 0.2384 | 5/5 | +1.37% |
| gated: tree + departure_net vs tree | 12 | -0.1575 | [-0.2725, -0.0530] | 0.0420 | 5/5 | +1.59% |
| gated: tree + departure_net vs tree | 24 | -0.0418 | [-0.1097, +0.0211] | 0.4712 | 5/5 | +0.40% |
| gated: tree + departure_net vs gated: tree + attention | 1 | -0.0407 | [-0.0842, -0.0037] | 0.1406 | 5/5 | +0.57% |
| gated: tree + departure_net vs gated: tree + attention | 3 | -0.0425 | [-0.1013, +0.0113] | 0.1406 | 5/5 | +0.50% |
| gated: tree + departure_net vs gated: tree + attention | 6 | -0.2021 | [-0.3415, -0.0603] | 0.0775 | 5/5 | +2.16% |
| gated: tree + departure_net vs gated: tree + attention | 12 | -0.1396 | [-0.2632, -0.0250] | 0.1341 | 5/5 | +1.41% |
| gated: tree + departure_net vs gated: tree + attention | 24 | -0.0975 | [-0.2103, -0.0134] | 0.0900 | 5/5 | +0.93% |
| gated: tree + departure_net vs static: tree + departure_net | 1 | -0.0079 | [-0.0245, +0.0086] | 1.0000 | 4/5 | +0.11% |
| gated: tree + departure_net vs static: tree + departure_net | 3 | +0.0059 | [-0.0328, +0.0397] | 1.0000 | 1/5 | -0.07% |
| gated: tree + departure_net vs static: tree + departure_net | 6 | -0.0394 | [-0.0961, +0.0206] | 0.9749 | 3/5 | +0.43% |
| gated: tree + departure_net vs static: tree + departure_net | 12 | -0.0071 | [-0.0506, +0.0412] | 1.0000 | 2/5 | +0.07% |
| gated: tree + departure_net vs static: tree + departure_net | 24 | -0.0032 | [-0.0268, +0.0193] | 1.0000 | 4/5 | +0.03% |

## Tree weight in each static fusion (8 folds)

* v2 1 h: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
* attention 1 h: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.9500000000000001]
* departure_net 1 h: [0.8, 0.8, 0.8, 0.8, 0.8, 0.8, 0.8, 0.8500000000000001]
* v2_no_embedding 1 h: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.9500000000000001, 1.0]
* v2 3 h: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
* attention 3 h: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
* departure_net 3 h: [0.8500000000000001, 0.8500000000000001, 0.8500000000000001, 0.8500000000000001, 0.8500000000000001, 0.8500000000000001, 0.8500000000000001, 0.8500000000000001]
* v2_no_embedding 3 h: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
* v2 6 h: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
* attention 6 h: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
* departure_net 6 h: [0.75, 0.75, 0.75, 0.75, 0.75, 0.75, 0.75, 0.8]
* v2_no_embedding 6 h: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
* v2 12 h: [0.9500000000000001, 0.9500000000000001, 0.9500000000000001, 0.9500000000000001, 0.9500000000000001, 1.0, 0.9500000000000001, 0.9500000000000001]
* attention 12 h: [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.9500000000000001, 0.9500000000000001]
* departure_net 12 h: [0.75, 0.75, 0.7000000000000001, 0.75, 0.7000000000000001, 0.75, 0.7000000000000001, 0.7000000000000001]
* v2_no_embedding 12 h: [0.9, 0.9, 0.9, 0.9, 0.9, 0.9500000000000001, 0.9, 0.9]
* v2 24 h: [0.9500000000000001, 0.9500000000000001, 0.9500000000000001, 1.0, 0.9500000000000001, 1.0, 0.9500000000000001, 0.9]
* attention 24 h: [0.9, 0.8500000000000001, 0.9, 0.9, 0.9, 0.9500000000000001, 0.9500000000000001, 0.8]
* departure_net 24 h: [0.65, 0.7000000000000001, 0.65, 0.7000000000000001, 0.7000000000000001, 0.7000000000000001, 0.7000000000000001, 0.55]
* v2_no_embedding 24 h: [0.8500000000000001, 0.8500000000000001, 0.9, 0.9, 0.9, 0.9, 0.9, 0.8]
