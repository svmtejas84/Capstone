# Terrain study: does real terrain improve the forecasts and the routing? (7 December 2026)

Question asked: *did we use the DEM? Has elevation been used for upwind and downwind dispersion? Are we actually modelling real-life terrain?*

Short answer:
- **Before this study, no.** Elevation reached the models only as one fixed number per station. Nothing used terrain between stations, so upwind and downwind transport was modelled as if the ground were flat.
- **We have now built and tested terrain-aware versions of every final model in both cities, and of the routing.**
- **Terrain does not improve the station forecasts.** In every model, real terrain is no better than the same terrain given to the wrong stations.
- **Terrain does matter for routing.** A flat-ground dose model under-counts what walkers and cyclists inhale by 12–14% on average.

## 1. Audit: where elevation was used before

| Place | Bengaluru | London | Terrain physics? |
|---|---|---|---|
| Node input | Channel 12 = SRTM elevation at the station's road node (z-score). A synthetic UTM-northing proxy until the October audit. | Channel 15 = Copernicus GLO-30 elevation at the station (z-score). This is a **surface** model, so it includes buildings. | Static per-station value only |
| Graph edges (GINEConv) | Arc length in metres | Arc length in metres | None. Raw metres also swamped the messages (see the explainability study). |
| Wind-direction penalty R_D | Bearing, wind cone, distance | Bearing, wind cone, distance | None. No up- or down-slope effect and no ridge blocking. |
| LightGBM / attention (London) | n/a | Elevation as a static feature; attention weights ignore geography | None |
| Routing dose | Flat: fixed speed and breathing rate per mode | n/a | None |
| Explainability | IG gives a static channel zero by construction | Same | Unmeasured |

An earlier Bengaluru round (v2h/v2j "W3") had tried terrain edges on older models. That work was null at 24 h and never carried into V5.

## 2. Terrain data

| | Bengaluru | London |
|---|---|---|
| Source | SRTM 1 arc-second (30 m) | Copernicus GLO-30 DSM, ground-filtered: grey opening over 7×7 pixels (about 210 m) removes buildings and tree stands narrower than that, then a 3×3 mean |
| Why this source | Already in the repo; little building height in a 30 m radar DEM of Bengaluru | The Environment Agency 1 m LiDAR DTM service returns HTTP 429 to this server. The filter is a standard bare-earth approximation. |
| Station ground elevation | 804–924 m (SD 31 m) | 0.7–65.9 m (SD 18 m) |
| Old value minus ground | −1.1 to +1.1 m | −2.3 to +7.7 m (mean +2.0 m from buildings in the DSM) |
| Median height difference between stations under 10 km apart | 30.5 m | 10.8 m |
| Station pairs under 10 km with a ridge more than 5 m above the line joining them | 91% | 58% |

Code: `london/model/terrain.py` (export a raster, then build). Outputs: `london/data/processed/static/terrain_london.{npz,json}` and `bangalore/data/processed/terrain_bangalore.{npz,json}`.

Per station the build gives ground elevation and the topographic position index at 500 m and 2 km (station minus mean ground in that radius: negative = valley, positive = hill). Per station pair it gives the height difference dz, the grade dz/distance, and the **barrier**: how far the ground profile rises above the straight line joining the two station ground levels, sampled every 25 m.

## 3. Terrain-aware models

Every terrain model comes in three variants of identical size. They differ only in what the terrain inputs contain:

| Variant | Terrain inputs |
|---|---|
| `tscaled` | **None.** Edges carry distance in km and the hourly wind component along the arc. The elevation channels are zero. This alone also fixes the raw-metre edge input. |
| `terrain` | **Real bare-earth terrain:** ground elevation and TPI as node channels. Per arc and per hour: dz, the ridge barrier, and wind × grade (positive = the wind pushes air uphill, negative = downhill drainage). |
| `terrain_shuffled` | The same inputs, but with terrain reassigned to the wrong stations by a fixed permutation (seed 4201). The values are realistic; the places are wrong. Real terrain must beat this to count. |

Models:

| Model | What changes | Code |
|---|---|---|
| London ST-PIGNN | Hour-varying 5-dimensional GINEConv edge features | `london/model/terrain_models.py`, `train_terrain.py` |
| London attention | A per-head additive attention bias from an MLP of the same 5 pair features, over all station pairs. It starts at zero, so the untrained model equals v3. | same |
| London LightGBM | Wind-weighted upwind PM2.5 within 15 km. For `terrain`, also ground elevation, TPI, and the upwind-weighted climb, barrier and wind × grade. | `london/model/lgbm_terrain.py` |
| Bengaluru V5 final (ST-PIGNN + daily lag) | Same edge design as London | `bangalore/final_blr_results/terrain_v6/` |

Training followed the frozen recipes: the same learning rates, lookbacks, epochs, early stopping, 5 seeds and checkpoint rule. That was 75 + 50 + 75 London fits and 75 Bengaluru fits. Comparisons use 5-seed ensembles on identical station-hours, a 7-day block bootstrap and a sign-flip test with Holm correction, exactly as in protocol v3.

Note: PyTorch 2.8's inference fast path of `TransformerEncoderLayer` returns NaN with a per-sample float attention mask. The terrain module switches that path off.

## 4. Results

### London, 2024 validation (selection evidence)

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| ST-PIGNN v3 (raw-metre edges) | 2.128 | 2.683 | 3.117 | 3.478 | 3.768 |
| ST-PIGNN, scaled edges + wind, no terrain | 2.051 | 2.629 | 3.130 | 3.500 | 3.731 |
| ST-PIGNN + terrain | 2.049 | 2.616 | 3.091 | 3.476 | 3.719 |
| ST-PIGNN + shuffled terrain | 2.048 | 2.616 | 3.108 | 3.459 | 3.724 |
| Attention v3 | 1.907 | 2.532 | 3.062 | 3.449 | 3.741 |
| Attention + terrain bias | 1.905 | 2.548 | 3.059 | 3.482 | 3.770 |
| Attention + shuffled terrain | 1.902 | 2.540 | 3.068 | 3.474 | 3.765 |
| LightGBM v3 | 2.010 | 2.579 | 3.042 | 3.479 | 3.764 |
| LightGBM + upwind PM2.5 | 2.004 | 2.577 | 3.046 | 3.478 | 3.767 |
| LightGBM + upwind terrain | 2.005 | 2.575 | 3.043 | 3.479 | 3.769 |
| LightGBM + shuffled terrain | 2.004 | 2.575 | 3.047 | 3.479 | 3.770 |
| v3 blend (final model) | 1.906 | 2.516 | 3.010 | 3.422 | 3.717 |
| Terrain blend (weights chosen on 2024) | 1.904 | 2.528 | 3.010 | 3.438 | 3.731 |

The paired tests (`london/results/protocol_v3/terrain_validation.md`) show:
- **Real vs shuffled terrain: no detectable difference in any model at any horizon.** All 15 comparisons are inconclusive, with differences within ±0.02 µg/m³.
- **Scaled edges vs raw-metre edges (ST-PIGNN):** −0.076 µg/m³ at 1 h (CI [−0.097, −0.060], Holm p < 0.001, 5/5 seeds), which counts as "better". At 3 h it is −0.054 (4/5 seeds). No difference at 6–24 h. Once the graph receives distances it can use, neighbour information helps short-range forecasts.
- **Upwind PM2.5 in LightGBM:** −0.006 at 1 h (5/5 seeds). Real, but negligible.
- **Terrain blend vs v3 blend:** no improvement. The final London model is unchanged.

### London, 2025 (post-test, exploratory)

2025 was scored once before these variants existed, so these numbers are a check, not new evidence.
- **ST-PIGNN, scaled vs raw-metre edges:** −0.071 at 1 h (5/5 seeds, "better") and −0.072 at 3 h. This replicates the validation result.
- **Real vs shuffled terrain:** no difference for the ST-PIGNN or LightGBM. For attention, the terrain bias makes 12 h and 24 h worse (4.040 and 4.693, against 3.921 and 4.452 for v3).
- **Terrain blend vs v3 blend:** 2.125, 2.782, 3.316, 3.879 and 4.421 against 2.136, 2.794, 3.322, 3.848 and 4.354. This is −0.5% at 1–6 h and worse at 12–24 h. It does not replace the v3 blend.

Full tables: `london/results/protocol_v3/terrain_test.md`.

### Bengaluru (V5 final model + SRTM terrain)

| Validation MAE | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| V5 final (ST-PIGNN + daily lag) | 4.064 | 5.054 | 5.533 | 5.630 | 5.913 |
| Scaled edges + wind, no terrain | 4.002 | 5.075 | 5.681 | 5.952 | 6.173 |
| + SRTM terrain | 4.066 | 5.034 | 5.680 | 6.055 | 6.216 |
| + shuffled terrain | 4.046 | 5.013 | 5.673 | 6.064 | 6.222 |

- **Real vs shuffled terrain:** inconclusive at every horizon, in both validation and test.
- **Scaled edges:** −0.062 at 1 h (5/5 seeds, CI touches 0), but **worse** at 6 h and 12 h (+0.15 and +0.32, "B better"). With only 15 stations, opening the neighbour channel lets the model overfit at longer horizons.
- **Exploratory test:** the terrain model loses to V5 by +0.33 to +1.14 µg/m³ at 3–24 h. **V5 stays the Bengaluru final model.**

Full tables: `bangalore/final_blr_results/terrain_v6/TERRAIN_RESULTS.md`.

### Why terrain does not help station forecasts here

- Both cities are gentle. Station ground spans 65 m in London and 120 m in Bengaluru, with median neighbour height differences of 11 m and 31 m. Strong terrain effects on PM2.5 (cold-air pooling, valley channelling, ridge blocking) need far larger relief.
- Each station's own PM2.5 history already carries any persistent terrain effect: a valley station that pools pollution has a higher anchor. The explainability study found the station's own history accounts for about half of every model's accuracy.
- The one hour-varying terrain effect, up- or down-slope transport, rides on cross-station information. That information adds little in either city except at 1–3 h.

## 5. Slope-aware routing (Bengaluru)

`bangalore/router/terrain_cost.py` and `gnn/graph_builder.attach_elevation` add SRTM elevation to every one of the 154,902 road nodes and a signed grade to every edge. The grade uses a 100 m minimum run, because SRTM is whole-metre at 30 m. Dose = concentration × breathing rate × time now accounts for both effects of slope:
- **Speed.** Walking follows Tobler's hiking function. Cycling uses a power balance: about 90 W on the flat for 85 kg, up to 1.8× that on climbs, and at most 9 m/s on descents.
- **Breathing rate.** Ventilation scales with the ACSM oxygen-uptake equations for walking and leg cycling. Downhill walking is treated as flat, which is conservative. Motorised two-wheelers are unchanged.

All factors equal 1 on flat ground, so a graph without elevation behaves exactly as before. Tests: `router/tests/test_terrain_cost.py` (11 pass).

Effect on 300 random trips 2–8 km apart, with uniform concentration so that only terrain matters (`scripts/terrain_routing_effect.py` → `results/terrain_routing_effect.md`):

| Mode | Flat model under-counts the true dose (mean / p90 / max) | Least-dose route changes | Dose saved by choosing the terrain-aware route (mean / p90 / max) |
|---|---|---|---|
| Walking | 12.0% / 17.1% / 25.7% | 87% of trips | 0.9% / 2.1% / 5.3% |
| Cycling | 13.7% / 27.6% / 50.0% | 96% of trips | 4.9% / 10.6% / 17.3% |

Bengaluru roads: 34% of road length is steeper than 2%, 11% steeper than 4%, and 3.5% steeper than 6%. The mean climb on a trip is 67 m. Most route changes are small detours of near-equal length.

## 6. Decisions

1. Final forecasting models are **unchanged** in both cities: the V5 Bengaluru model and the v3 London blend. Terrain is now modelled and tested, and it does not help.
2. Routing now uses **slope-aware dose**. It changes dose by 12–14% on average and is grounded in standard physiology.
3. **London ST-PIGNN: scaled edge inputs plus hourly wind are recommended at 1–3 h.** This is validated on 2024 and replicated on 2025. It does not make the ST-PIGNN better than the blend.
4. Open: replace the ground-filtered DSM with the EA 1 m LiDAR DTM when the service allows. Add boundary-layer height (stability) to the weather inputs; this is the main real-world dispersion factor still missing.
