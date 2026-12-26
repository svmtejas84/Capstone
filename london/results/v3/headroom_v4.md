# ST-PIGNN v3 headroom, protocol v4, validation (development only)

MAE (µg/m³) of 5-seed ensembles on common station-hours. Fusion weights are cross-fitted over 8 blocks.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| tree | 2.070 | 2.615 | 3.122 | 3.679 | 4.181 |
| lightgbm | 2.080 | 2.624 | 3.126 | 3.679 | 4.204 |
| v2 | 1.971 | 2.528 | 3.142 | 3.677 | 4.319 |
| attention | 1.995 | 2.581 | 3.144 | 3.706 | 4.236 |
| departure_net | 2.065 | 2.612 | 3.163 | 3.720 | 4.300 |
| v2_self_only | 2.041 | 2.601 | 3.134 |  |  |
| static: tree + v2 | 1.964 | 2.510 | 3.072 | 3.621 | 4.177 |
| gated: tree + v2 | 1.962 | 2.509 | 3.079 | 3.629 | 4.182 |
| static: tree + attention | 1.983 | 2.537 | 3.069 | 3.620 | 4.149 |
| gated: tree + attention | 1.979 | 2.537 | 3.076 | 3.636 | 4.185 |
| static: tree + departure_net | 2.029 | 2.562 | 3.083 | 3.648 | 4.196 |
| gated: tree + departure_net | 2.026 | 2.563 | 3.089 | 3.659 | 4.208 |
| static: tree + v2_self_only | 2.023 | 2.561 | 3.078 |  |  |
| gated: tree + v2_self_only | 2.020 | 2.562 | 3.086 |  |  |
| static: tree + mean(v2, attention) | 1.965 | 2.517 | 3.065 | 3.617 | 4.161 |

## Contrasts (A − B; negative = A better)

| A vs B | h | Difference | 95% CI | Holm p | Matched seeds | Gain |
|---|---|---|---|---|---|---|
| static: tree + v2 vs tree | 1 | -0.1061 | [-0.1421, -0.0767] | 0.0005 | 5/5 | +5.12% |
| static: tree + v2 vs tree | 3 | -0.1044 | [-0.1371, -0.0697] | 0.0005 | 5/5 | +3.99% |
| static: tree + v2 vs tree | 6 | -0.0500 | [-0.0731, -0.0204] | 0.0006 | 5/5 | +1.60% |
| static: tree + v2 vs tree | 12 | -0.0589 | [-0.0974, -0.0198] | 0.0006 | 5/5 | +1.60% |
| static: tree + v2 vs tree | 24 | -0.0044 | [-0.0294, +0.0254] | 0.7835 | 3/5 | +0.10% |
| static: tree + v2 vs static: tree + attention | 1 | -0.0185 | [-0.0268, -0.0118] | 0.0005 | 5/5 | +0.93% |
| static: tree + v2 vs static: tree + attention | 3 | -0.0266 | [-0.0368, -0.0165] | 0.0005 | 5/5 | +1.05% |
| static: tree + v2 vs static: tree + attention | 6 | +0.0023 | [-0.0094, +0.0172] | 1.0000 | 1/5 | -0.07% |
| static: tree + v2 vs static: tree + attention | 12 | +0.0005 | [-0.0142, +0.0217] | 1.0000 | 1/5 | -0.01% |
| static: tree + v2 vs static: tree + attention | 24 | +0.0279 | [-0.0005, +0.0580] | 0.1959 | 2/5 | -0.67% |
| static: tree + v2 vs static: tree + v2_self_only | 1 | -0.0590 | [-0.0752, -0.0450] | 0.0003 | 5/5 | +2.91% |
| static: tree + v2 vs static: tree + v2_self_only | 3 | -0.0504 | [-0.0732, -0.0294] | 0.0003 | 5/5 | +1.97% |
| static: tree + v2 vs static: tree + v2_self_only | 6 | -0.0061 | [-0.0272, +0.0142] | 0.5305 | 3/5 | +0.20% |
| gated: tree + v2 vs tree | 1 | -0.1078 | [-0.1455, -0.0769] | 0.0005 | 5/5 | +5.21% |
| gated: tree + v2 vs tree | 3 | -0.1056 | [-0.1386, -0.0704] | 0.0005 | 5/5 | +4.04% |
| gated: tree + v2 vs tree | 6 | -0.0429 | [-0.0687, -0.0122] | 0.0111 | 5/5 | +1.37% |
| gated: tree + v2 vs tree | 12 | -0.0505 | [-0.0889, -0.0096] | 0.0111 | 5/5 | +1.37% |
| gated: tree + v2 vs tree | 24 | +0.0010 | [-0.0258, +0.0339] | 0.9460 | 2/5 | -0.02% |
| gated: tree + v2 vs gated: tree + attention | 1 | -0.0170 | [-0.0259, -0.0097] | 0.0005 | 5/5 | +0.86% |
| gated: tree + v2 vs gated: tree + attention | 3 | -0.0279 | [-0.0382, -0.0174] | 0.0005 | 4/5 | +1.10% |
| gated: tree + v2 vs gated: tree + attention | 6 | +0.0027 | [-0.0135, +0.0205] | 1.0000 | 2/5 | -0.09% |
| gated: tree + v2 vs gated: tree + attention | 12 | -0.0073 | [-0.0260, +0.0123] | 1.0000 | 3/5 | +0.20% |
| gated: tree + v2 vs gated: tree + attention | 24 | -0.0029 | [-0.0408, +0.0340] | 1.0000 | 4/5 | +0.07% |
| gated: tree + v2 vs gated: tree + v2_self_only | 1 | -0.0573 | [-0.0736, -0.0439] | 0.0003 | 5/5 | +2.84% |
| gated: tree + v2 vs gated: tree + v2_self_only | 3 | -0.0529 | [-0.0781, -0.0308] | 0.0003 | 5/5 | +2.07% |
| gated: tree + v2 vs gated: tree + v2_self_only | 6 | -0.0075 | [-0.0313, +0.0146] | 0.4872 | 3/5 | +0.24% |
| gated: tree + v2 vs static: tree + v2 | 1 | -0.0017 | [-0.0042, +0.0003] | 0.3654 | 5/5 | +0.09% |
| gated: tree + v2 vs static: tree + v2 | 3 | -0.0011 | [-0.0042, +0.0015] | 0.7581 | 1/5 | +0.04% |
| gated: tree + v2 vs static: tree + v2 | 6 | +0.0071 | [-0.0012, +0.0146] | 0.1700 | 0/5 | -0.23% |
| gated: tree + v2 vs static: tree + v2 | 12 | +0.0084 | [-0.0008, +0.0175] | 0.1245 | 0/5 | -0.23% |
| gated: tree + v2 vs static: tree + v2 | 24 | +0.0054 | [-0.0132, +0.0252] | 0.7581 | 0/5 | -0.13% |
| static: tree + departure_net vs tree | 1 | -0.0411 | [-0.0642, -0.0234] | 0.0005 | 5/5 | +1.99% |
| static: tree + departure_net vs tree | 3 | -0.0522 | [-0.0707, -0.0336] | 0.0005 | 5/5 | +2.00% |
| static: tree + departure_net vs tree | 6 | -0.0388 | [-0.0650, -0.0094] | 0.0258 | 5/5 | +1.24% |
| static: tree + departure_net vs tree | 12 | -0.0311 | [-0.0756, +0.0210] | 0.4888 | 4/5 | +0.84% |
| static: tree + departure_net vs tree | 24 | +0.0151 | [-0.0096, +0.0500] | 0.4888 | 0/5 | -0.36% |
| static: tree + departure_net vs static: tree + attention | 1 | +0.0465 | [+0.0329, +0.0614] | 0.0005 | 0/5 | -2.34% |
| static: tree + departure_net vs static: tree + attention | 3 | +0.0256 | [+0.0052, +0.0460] | 0.0220 | 1/5 | -1.01% |
| static: tree + departure_net vs static: tree + attention | 6 | +0.0134 | [-0.0046, +0.0330] | 0.1560 | 2/5 | -0.44% |
| static: tree + departure_net vs static: tree + attention | 12 | +0.0283 | [-0.0162, +0.0764] | 0.2120 | 1/5 | -0.78% |
| static: tree + departure_net vs static: tree + attention | 24 | +0.0473 | [+0.0073, +0.0876] | 0.0888 | 0/5 | -1.14% |
| static: tree + departure_net vs static: tree + v2_self_only | 1 | +0.0060 | [+0.0007, +0.0115] | 0.1095 | 3/5 | -0.30% |
| static: tree + departure_net vs static: tree + v2_self_only | 3 | +0.0018 | [-0.0078, +0.0100] | 0.8979 | 3/5 | -0.07% |
| static: tree + departure_net vs static: tree + v2_self_only | 6 | +0.0050 | [-0.0095, +0.0162] | 0.8979 | 4/5 | -0.16% |
| gated: tree + departure_net vs tree | 1 | -0.0444 | [-0.0717, -0.0241] | 0.0005 | 5/5 | +2.14% |
| gated: tree + departure_net vs tree | 3 | -0.0519 | [-0.0708, -0.0335] | 0.0005 | 5/5 | +1.98% |
| gated: tree + departure_net vs tree | 6 | -0.0323 | [-0.0600, +0.0008] | 0.1605 | 5/5 | +1.04% |
| gated: tree + departure_net vs tree | 12 | -0.0201 | [-0.0663, +0.0352] | 0.4805 | 4/5 | +0.55% |
| gated: tree + departure_net vs tree | 24 | +0.0265 | [-0.0038, +0.0681] | 0.4000 | 0/5 | -0.63% |
| gated: tree + departure_net vs gated: tree + attention | 1 | +0.0464 | [+0.0337, +0.0604] | 0.0005 | 0/5 | -2.34% |
| gated: tree + departure_net vs gated: tree + attention | 3 | +0.0258 | [+0.0059, +0.0482] | 0.0140 | 1/5 | -1.02% |
| gated: tree + departure_net vs gated: tree + attention | 6 | +0.0133 | [-0.0088, +0.0358] | 0.3975 | 2/5 | -0.43% |
| gated: tree + departure_net vs gated: tree + attention | 12 | +0.0231 | [-0.0185, +0.0690] | 0.5177 | 1/5 | -0.64% |
| gated: tree + departure_net vs gated: tree + attention | 24 | +0.0227 | [-0.0221, +0.0648] | 0.5177 | 1/5 | -0.54% |
| gated: tree + departure_net vs gated: tree + v2_self_only | 1 | +0.0061 | [+0.0002, +0.0121] | 0.1425 | 3/5 | -0.30% |
| gated: tree + departure_net vs gated: tree + v2_self_only | 3 | +0.0008 | [-0.0095, +0.0101] | 1.0000 | 3/5 | -0.03% |
| gated: tree + departure_net vs gated: tree + v2_self_only | 6 | +0.0031 | [-0.0118, +0.0153] | 1.0000 | 4/5 | -0.10% |
| gated: tree + departure_net vs static: tree + departure_net | 1 | -0.0032 | [-0.0076, +0.0001] | 0.2925 | 5/5 | +0.16% |
| gated: tree + departure_net vs static: tree + departure_net | 3 | +0.0003 | [-0.0023, +0.0036] | 0.8256 | 2/5 | -0.01% |
| gated: tree + departure_net vs static: tree + departure_net | 6 | +0.0065 | [-0.0013, +0.0142] | 0.2925 | 0/5 | -0.21% |
| gated: tree + departure_net vs static: tree + departure_net | 12 | +0.0110 | [-0.0002, +0.0229] | 0.2395 | 0/5 | -0.30% |
| gated: tree + departure_net vs static: tree + departure_net | 24 | +0.0114 | [+0.0008, +0.0241] | 0.2395 | 0/5 | -0.27% |

## Tree weight in each static fusion (8 folds)

* v2 1 h: [0.25, 0.25, 0.2, 0.2, 0.2, 0.2, 0.2, 0.2]
* attention 1 h: [0.30000000000000004, 0.35000000000000003, 0.30000000000000004, 0.30000000000000004, 0.30000000000000004, 0.25, 0.25, 0.25]
* departure_net 1 h: [0.5, 0.5, 0.45, 0.5, 0.45, 0.45, 0.45, 0.45]
* v2_self_only 1 h: [0.4, 0.45, 0.35000000000000003, 0.4, 0.4, 0.35000000000000003, 0.35000000000000003, 0.35000000000000003]
* v2 3 h: [0.35000000000000003, 0.30000000000000004, 0.30000000000000004, 0.30000000000000004, 0.30000000000000004, 0.30000000000000004, 0.25, 0.30000000000000004]
* attention 3 h: [0.45, 0.45, 0.4, 0.4, 0.4, 0.4, 0.4, 0.4]
* departure_net 3 h: [0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.45, 0.5]
* v2_self_only 3 h: [0.5, 0.45, 0.45, 0.45, 0.45, 0.45, 0.45, 0.45]
* v2 6 h: [0.6000000000000001, 0.5, 0.55, 0.55, 0.55, 0.55, 0.55, 0.55]
* attention 6 h: [0.6000000000000001, 0.5, 0.55, 0.55, 0.55, 0.55, 0.55, 0.55]
* departure_net 6 h: [0.6000000000000001, 0.5, 0.6000000000000001, 0.6000000000000001, 0.6000000000000001, 0.6000000000000001, 0.6000000000000001, 0.6000000000000001]
* v2_self_only 6 h: [0.6000000000000001, 0.45, 0.5, 0.55, 0.5, 0.55, 0.5, 0.55]
* v2 12 h: [0.55, 0.45, 0.45, 0.5, 0.5, 0.5, 0.5, 0.5]
* attention 12 h: [0.6000000000000001, 0.5, 0.5, 0.55, 0.55, 0.55, 0.55, 0.55]
* departure_net 12 h: [0.65, 0.45, 0.6000000000000001, 0.6000000000000001, 0.55, 0.6000000000000001, 0.55, 0.6000000000000001]
* v2 24 h: [0.75, 0.7000000000000001, 0.8, 0.8, 0.8, 0.8, 0.8500000000000001, 0.8]
* attention 24 h: [0.65, 0.55, 0.6000000000000001, 0.6000000000000001, 0.6000000000000001, 0.65, 0.6000000000000001, 0.6000000000000001]
* departure_net 24 h: [0.9, 0.6000000000000001, 0.9, 0.8500000000000001, 0.8500000000000001, 0.8500000000000001, 0.8500000000000001, 0.8500000000000001]
