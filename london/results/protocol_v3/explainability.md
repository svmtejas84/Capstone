# London v3: what the final models rely on (2025 test sample)

Frozen models, 5 seeds each, the same 2025 issue hours for every model. Integrated Gradients (neural models) and TreeSHAP (LightGBM) give each input a share of the forecast; permutation importance gives the rise in MAE (µg/m³) when an input group is taken from other, random hours. Method notes: `model/explain_core.py`. These describe the models, not the atmosphere: they are not causal.

## Bengaluru model (GINEConv-GRU): share of attribution by input group

| Group | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---:|---:|---:|---:|---:|
| PM2.5 history | 30.2% | 29.1% | 31.7% | 36.5% | 38.4% |
| PM10 | 7.9% | 5.4% | 4.6% | 4.2% | 4.8% |
| NO2 | 4.5% | 4.0% | 3.8% | 3.8% | 4.8% |
| wind | 15.2% | 11.8% | 14.7% | 19.3% | 17.2% |
| temperature | 8.5% | 20.1% | 12.4% | 4.9% | 8.3% |
| humidity | 13.4% | 7.7% | 4.7% | 5.8% | 3.4% |
| pressure | 4.3% | 6.4% | 9.5% | 13.5% | 11.5% |
| precipitation | 3.2% | 3.3% | 2.8% | 1.2% | 0.8% |
| elevation | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| calendar | 12.6% | 12.2% | 15.8% | 10.9% | 10.7% |

**Permutation importance (Bengaluru model (GINEConv-GRU))**: rise in MAE, µg/m³ (% of the sample MAE)

| Group | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---:|---:|---:|---:|---:|
| PM2.5 history | +1.584 (+65%) | +1.738 (+62%) | +2.015 (+63%) | +2.396 (+60%) | +2.304 (+46%) |
| PM10 | +0.059 (+2%) | +0.018 (+1%) | +0.014 (+0%) | +0.011 (+0%) | -0.002 (-0%) |
| NO2 | +0.024 (+1%) | +0.019 (+1%) | +0.010 (+0%) | +0.051 (+1%) | +0.023 (+0%) |
| wind | +0.170 (+7%) | +0.381 (+14%) | +0.396 (+12%) | +0.584 (+15%) | +0.212 (+4%) |
| temperature | +0.082 (+3%) | +0.216 (+8%) | +0.211 (+7%) | +0.112 (+3%) | +0.018 (+0%) |
| humidity | +0.096 (+4%) | +0.031 (+1%) | +0.065 (+2%) | +0.188 (+5%) | -0.031 (-1%) |
| pressure | +0.026 (+1%) | +0.003 (+0%) | +0.101 (+3%) | +0.072 (+2%) | +0.065 (+1%) |
| precipitation | +0.018 (+1%) | +0.016 (+1%) | +0.027 (+1%) | -0.007 (-0%) | -0.005 (-0%) |
| calendar | +0.119 (+5%) | +0.183 (+7%) | +0.270 (+8%) | +0.252 (+6%) | +0.118 (+2%) |
| other stations (all channels) | +0.000 (+0%) | -0.000 (-0%) | -0.000 (-0%) | +0.000 (+0%) | -0.000 (-0%) |
| *sample MAE* | 2.424 | 2.788 | 3.213 | 4.024 | 5.024 |

| Where the attribution sits | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---:|---:|---:|---:|---:|
| station: own | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| station: nearest4 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| station: other | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| lookback: 0-2 h ago | 70.5% | 73.5% | 64.9% | 61.7% | 67.2% |
| lookback: 3-11 h ago | 29.5% | 26.5% | 35.1% | 38.3% | 32.8% |
| IG completeness error, mean / max (z units) | 1.8e-04 / 1.8e-02 | 4.0e-04 / 3.1e-02 | 4.1e-04 / 3.4e-02 | 4.2e-04 / 5.3e-02 | 5.7e-04 / 5.9e-02 |
| mean total |attribution| (z units) | 2.691 | 3.351 | 3.642 | 3.381 | 2.943 |

## attention: share of attribution by input group

| Group | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---:|---:|---:|---:|---:|
| PM2.5 history | 44.8% | 37.2% | 34.2% | 36.6% | 37.1% |
| PM10 | 7.1% | 7.8% | 7.5% | 6.3% | 6.7% |
| NO2 | 6.6% | 6.2% | 6.2% | 6.9% | 7.4% |
| wind | 9.1% | 11.5% | 13.5% | 15.2% | 15.5% |
| temperature | 6.8% | 11.5% | 9.1% | 5.2% | 6.5% |
| humidity | 5.7% | 5.2% | 5.5% | 5.9% | 4.9% |
| pressure | 4.4% | 4.2% | 6.1% | 7.3% | 6.5% |
| precipitation | 1.3% | 2.2% | 2.1% | 1.5% | 1.8% |
| elevation | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| calendar | 14.3% | 14.0% | 15.8% | 15.0% | 13.6% |

**Permutation importance (attention)**: rise in MAE, µg/m³ (% of the sample MAE)

| Group | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---:|---:|---:|---:|---:|
| PM2.5 history | +1.669 (+74%) | +1.802 (+66%) | +2.034 (+66%) | +2.070 (+51%) | +2.268 (+46%) |
| PM10 | +0.016 (+1%) | +0.021 (+1%) | +0.007 (+0%) | +0.017 (+0%) | +0.067 (+1%) |
| NO2 | +0.048 (+2%) | +0.036 (+1%) | +0.059 (+2%) | +0.100 (+2%) | +0.114 (+2%) |
| wind | +0.123 (+5%) | +0.386 (+14%) | +0.425 (+14%) | +0.472 (+12%) | +0.269 (+5%) |
| temperature | +0.058 (+3%) | +0.240 (+9%) | +0.248 (+8%) | +0.101 (+2%) | +0.033 (+1%) |
| humidity | +0.024 (+1%) | +0.031 (+1%) | +0.095 (+3%) | +0.186 (+5%) | -0.018 (-0%) |
| pressure | +0.006 (+0%) | -0.006 (-0%) | +0.065 (+2%) | +0.044 (+1%) | +0.085 (+2%) |
| precipitation | +0.015 (+1%) | +0.022 (+1%) | +0.029 (+1%) | -0.001 (-0%) | +0.003 (+0%) |
| calendar | +0.112 (+5%) | +0.153 (+6%) | +0.307 (+10%) | +0.200 (+5%) | +0.096 (+2%) |
| other stations (all channels) | +1.168 (+52%) | +0.950 (+35%) | +0.745 (+24%) | +0.610 (+15%) | +0.290 (+6%) |
| *sample MAE* | 2.244 | 2.740 | 3.096 | 4.071 | 4.901 |

| Where the attribution sits | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---:|---:|---:|---:|---:|
| station: own | 33.4% | 34.3% | 38.6% | 42.4% | 38.1% |
| station: nearest4 | 9.1% | 7.7% | 7.2% | 6.7% | 6.5% |
| station: other | 57.5% | 58.0% | 54.3% | 50.9% | 55.4% |
| lookback: 0-2 h ago | 73.9% | 73.0% | 70.8% | 69.4% | 74.4% |
| lookback: 3-11 h ago | 13.4% | 17.6% | 22.7% | 21.7% | 20.2% |
| lookback: 12-23 h ago | 6.2% | 5.6% | 6.5% | 6.0% | 5.4% |
| lookback: 24-47 h ago | 6.6% | 3.8% | – | 2.9% | – |
| attention lookback (h) | 48 | 48 | 24 | 48 | 24 |
| IG completeness error, mean / max (z units) | 1.2e-03 / 4.6e-02 | 1.4e-03 / 3.2e-02 | 1.8e-03 / 3.5e-02 | 1.7e-03 / 2.8e-02 | 1.6e-03 / 3.3e-02 |
| mean total |attribution| (z units) | 5.371 | 5.230 | 4.892 | 4.935 | 4.919 |

## LightGBM: share of attribution by input group

| Group | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---:|---:|---:|---:|---:|
| PM2.5 history | 46.5% | 44.2% | 45.3% | 55.1% | 51.2% |
| other stations PM2.5 | 18.0% | 11.5% | 5.6% | 2.8% | 5.2% |
| PM10 | 1.7% | 0.8% | 0.8% | 0.2% | 0.2% |
| NO2 | 3.3% | 1.8% | 1.1% | 0.1% | 0.3% |
| wind | 7.3% | 11.9% | 14.9% | 14.3% | 14.4% |
| temperature | 2.4% | 3.9% | 2.5% | 1.6% | 2.6% |
| humidity | 3.8% | 3.1% | 3.6% | 3.7% | 1.5% |
| pressure | 0.8% | 1.3% | 2.2% | 3.2% | 5.9% |
| precipitation | 3.2% | 4.3% | 4.6% | 2.6% | 3.5% |
| elevation | 0.1% | 0.0% | 0.1% | 0.0% | 0.1% |
| calendar | 6.0% | 11.3% | 14.4% | 10.7% | 8.7% |
| station identity | 6.9% | 5.9% | 4.9% | 5.6% | 6.5% |

**Permutation importance (LightGBM)**: rise in MAE, µg/m³ (% of the sample MAE)

| Group | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---:|---:|---:|---:|---:|
| PM2.5 history | +1.385 (+58%) | +1.526 (+56%) | +2.039 (+68%) | +2.429 (+61%) | +2.268 (+48%) |
| PM10 | -0.001 (-0%) | -0.004 (-0%) | -0.003 (-0%) | +0.001 (+0%) | -0.002 (-0%) |
| NO2 | +0.009 (+0%) | +0.001 (+0%) | +0.002 (+0%) | +0.002 (+0%) | +0.000 (+0%) |
| wind | +0.129 (+5%) | +0.387 (+14%) | +0.426 (+14%) | +0.368 (+9%) | +0.241 (+5%) |
| temperature | +0.018 (+1%) | +0.045 (+2%) | +0.047 (+2%) | +0.028 (+1%) | +0.006 (+0%) |
| humidity | +0.028 (+1%) | +0.012 (+0%) | -0.034 (-1%) | +0.036 (+1%) | -0.006 (-0%) |
| pressure | +0.005 (+0%) | +0.009 (+0%) | +0.048 (+2%) | -0.007 (-0%) | +0.043 (+1%) |
| precipitation | +0.011 (+0%) | +0.019 (+1%) | +0.075 (+3%) | -0.002 (-0%) | +0.052 (+1%) |
| other stations PM2.5 | +0.369 (+16%) | +0.374 (+14%) | +0.113 (+4%) | +0.019 (+0%) | -0.026 (-1%) |
| calendar | +0.069 (+3%) | +0.159 (+6%) | +0.358 (+12%) | +0.251 (+6%) | +0.173 (+4%) |
| *sample MAE* | 2.378 | 2.712 | 2.983 | 3.963 | 4.767 |

Top LightGBM features by mean |SHAP| (6 h): `pm25_value_z`, `cds_era5_v10_m_s_z`, `target_hour`, `pm25_minus_network`, `anchor_z`, `station`, `target_dayofyear`, `cds_era5_u10_m_s_z_mean6`, `cds_era5_precipitation_1h_mm_z`, `cds_era5_u10_m_s_z`

## Why the graph carries no neighbour information

The Bengaluru model's GINEConv layers receive the raw distance in metres as the edge feature (median 2716 m). In the first layer the edge term of each message is about 3829 times larger than the sending station's own embedding (median 1413 vs 0.37), and 55% of message units are switched off by the ReLU whatever the neighbour reports. Neighbour messages therefore act as a near-constant, distance-dependent offset, which LayerNorm then scales away; the station's own inputs reach the output through the residual path. This matches the attribution (own station about 100%) and the RQ1 result (no benefit from the real graph over self-loops or rewiring).

## Attention weights

| | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---:|---:|---:|---:|---:|
| weight on itself | 0.024 | 0.021 | 0.020 | 0.021 | 0.022 |
| uniform weight (1/N) | 0.024 | 0.024 | 0.024 | 0.024 | 0.024 |
| weight on 4 nearest | 0.118 | 0.112 | 0.111 | 0.112 | 0.111 |
| same, if uniform | 0.095 | 0.095 | 0.095 | 0.095 | 0.095 |
| Spearman ρ, weight vs distance | 0.112 | 0.241 | 0.189 | 0.071 | 0.060 |
