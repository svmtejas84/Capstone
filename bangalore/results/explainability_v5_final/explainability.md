# Bengaluru final model (V5 ST-PIGNN + daily lag): what it relies on

Test period 2025-09-23 to 2026-03-28 (examined in earlier rounds, so descriptive only), fixed sample of issue hours, 5 frozen seeds. Integrated Gradients share by input group, lookback age and station; permutation importance as the rise in MAE (µg/m³) when a group is taken from other random hours. Not causal. Method: `london/model/explain_core.py`.

## Share of Integrated Gradients attribution by input group

| Group | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---:|---:|---:|---:|---:|
| PM2.5 history | 36.1% | 35.8% | 38.5% | 44.6% | 31.0% |
| daily lag (PM2.5 24 h before target) | 8.0% | 13.1% | 14.9% | 17.5% | 14.5% |
| PM10 | 2.9% | 1.8% | 2.1% | 2.0% | 1.8% |
| NO2 | 7.4% | 3.6% | 4.0% | 4.6% | 5.8% |
| SO2 | 1.4% | 1.5% | 1.5% | 2.6% | 2.0% |
| CO | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| wind | 9.8% | 9.7% | 7.3% | 6.5% | 8.9% |
| temperature | 8.7% | 2.7% | 4.0% | 5.1% | 8.8% |
| humidity | 5.8% | 4.8% | 4.9% | 3.8% | 5.4% |
| pressure | 9.7% | 18.0% | 14.8% | 6.8% | 10.0% |
| elevation | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| calendar | 10.3% | 9.0% | 8.0% | 6.6% | 11.8% |

## Permutation importance: rise in MAE, µg/m³ (% of sample MAE)

| Group | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---:|---:|---:|---:|---:|
| PM2.5 history | +3.88 (+38%) | +6.86 (+54%) | +12.42 (+94%) | +9.38 (+63%) | +0.74 (+6%) |
| daily lag (PM2.5 24 h before target) | +0.65 (+6%) | +1.46 (+11%) | +2.73 (+21%) | +2.68 (+18%) | +1.81 (+14%) |
| PM10 | +0.10 (+1%) | +0.08 (+1%) | +0.04 (+0%) | +0.08 (+1%) | +0.03 (+0%) |
| NO2 | -0.01 (-0%) | +0.01 (+0%) | -0.04 (-0%) | +0.01 (+0%) | -0.04 (-0%) |
| SO2 | -0.01 (-0%) | +0.00 (+0%) | -0.01 (-0%) | +0.02 (+0%) | -0.01 (-0%) |
| CO | -0.00 (-0%) | +0.00 (+0%) | +0.00 (+0%) | +0.00 (+0%) | -0.00 (-0%) |
| wind | +0.05 (+1%) | +0.01 (+0%) | +0.04 (+0%) | -0.02 (-0%) | -0.02 (-0%) |
| temperature | +0.12 (+1%) | +0.00 (+0%) | -0.06 (-0%) | +0.15 (+1%) | +0.39 (+3%) |
| humidity | +0.12 (+1%) | +0.04 (+0%) | +0.17 (+1%) | +0.22 (+1%) | +0.12 (+1%) |
| pressure | +0.03 (+0%) | +0.31 (+2%) | -0.02 (-0%) | -0.08 (-1%) | -0.03 (-0%) |
| calendar | +0.06 (+1%) | +0.11 (+1%) | +0.28 (+2%) | -0.08 (-1%) | +0.11 (+1%) |
| other stations (all channels) | +0.00 (+0%) | -0.00 (-0%) | -0.00 (-0%) | -0.00 (-0%) | -0.00 (-0%) |
| *sample MAE* | 10.23 | 12.74 | 13.26 | 14.86 | 12.70 |

## Where the attribution sits

| | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---:|---:|---:|---:|---:|
| station: own | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| station: nearest4 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| station: other | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| lookback: 0-2 h ago | 69.5% | 70.7% | 76.3% | 78.3% | 71.6% |
| lookback: 3-11 h ago | 30.5% | 29.3% | 23.7% | 21.7% | 28.4% |
| IG completeness error, mean / max (z units) | 5.3e-08 / 1.5e-06 | 9.2e-08 / 8.9e-07 | 1.1e-07 / 9.5e-07 | 1.2e-07 / 8.3e-07 | 7.9e-08 / 7.2e-07 |

GINEConv edge-term check (6 h, seed 11): raw distance median 4499 m; edge term 6187x the sender embedding; 55% of message units always off. Neighbour messages carry almost no information about the neighbour's inputs.

| forecasts explained | 1418 | 1394 | 1383 | 1356 | 1383 |
