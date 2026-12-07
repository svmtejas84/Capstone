# London protocol v3: all the data, every model, a clean 2025 test (2026-12-06)

**Outcome (2025 scored once, 22:50 UTC):** the blend beats the Bengaluru model at all five horizons (−0.13 to −0.21 µg/m³, 3–9%, Holm p = 0.0005); the Bengaluru model beats ridge at 1–12 h, inconclusive at 24 h; RQ1 graph no benefit. Tables: `results/protocol_v3/comparisons_test.md`, `analysis_test.md`.

**Addition (2026-12-07): forecast weather.** Rescoring the frozen models on 2025 with archived ECMWF IFS forecasts instead of ERA5 costs each model at most about 1% MAE, and every conclusion above holds under both the latest-run and previous-day forecasts. See the section at the end and `results/protocol_v3/weather_sensitivity_test.md`.


**Status: plan (amended 14:10 UTC with the 25% training-coverage rule for network stations, still before any 2025 value was read), written before any 2025 PM2.5 value or 2025 model input was examined.** The only 2025 information looked at so far is which station-hours have a valid ratified PM2.5 value (the coverage mask), for the 21 v1 stations. Tejas asked to "use all the data and go with everything" and to see the plan first.

## Why a v3

* v1 (Bengaluru model on 21 stations) scored 2024 once; v2 (LightGBM, attention) could only be scored on 2024 **post-test**. 2024 can no longer give a clean answer.
* 2025 is untouched, but the 21-station network thins badly in 2025 (only 10 of 21 stations have ≥ 50% valid hours; Southwark sites ~20%, HP1 none). Testing frozen 21-station models there would mostly measure how they cope with missing inputs.
* So v3 **retrains everything on more data and more stations**, selects on 2024, and tests once on 2025.

## Data

| Item | v3 choice | Reason |
|---|---|---|
| Years | 2021-01-01 to 2025-12-31 (ratified). 2026 Jan–Oct as a secondary, labelled **provisional**. | All ratified data available. 2026 is mostly provisional (about 3% ratified), so it cannot be the main test. |
| Stations (inputs) | Universe: **every LAQN site with PM2.5 observed in 2021 or later** (71 sites, from the archive inventory; all inside the ERA5 box). Model network: those with **≥ 25% valid ratified PM2.5 hours in 2021–2023**, so the model has seen each input station in training; exact-coordinate aliases keep the better-covered site (`model/select_network_v3.py`, masks only). Missing hours stay zero + mask. | More stations give the spatial models more to work with and keep the network denser in 2025. A site that only opens in 2025 has no training history, so feeding it in would show the models inputs they never learned to use. |
| Stations (scored) | Validation: sites with ≥ 50% valid PM2.5 hours in 2024. Test: sites with ≥ 50% in 2025. Decided from coverage masks only, before any value is read. Every result is also reported on all sites with any data. | Same rule as v1, applied per period. |
| Channels | PM2.5 (target), PM10, NO2 (value, valid, age); ERA5 per site (u10, v10, t2m, RH, pressure, precipitation); elevation; FINE ÷ 1.06 for Fidas gaps where PM25m is missing. | Same as v1. |
| QA | Ratified only for targets and inputs (provisional only in the 2026 secondary). Negatives kept. | Same as v1. |
| Weather | ERA5 retrospective, as v1 ("perfect weather"). The 2025 file is downloaded; 2026 is queued. | Same as v1. |

## Split

* **Train 2021-01-01 to 2023-12-31** (three years).
* **Validate 2024** (all selection: learning rates, lookbacks, tree settings, λ, ensemble weights, best baseline).
* **Test 2025, scored once**, after `results/protocol_v3/VALIDATION_SELECTION.json` is committed and pushed.
* 24 h embargo at each boundary; issue-time rule unchanged (pollutant inputs from hours ≤ c − 1); horizons 1, 3, 6, 12, 24 h. Normalisation statistics from 2021–2023 only.

2024 was seen by v1 and v2, but here it is used only to choose settings, which does not bias the 2025 test.

## Models (everything)

| Group | Models | Fits |
|---|---|---|
| Baselines | persistence, same-hour-yesterday, climatology, station mean, ridge | CPU |
| Bengaluru model, full replication | LR selection; original 4-NN graph, self-loops and rewired (RQ1); lag24 (RQ2) and its graph crosses; six penalty families × three λ at 6 h (RQ3); 5 seeds | about 220, GPU |
| LightGBM | v2 features (network and 4-NN features recomputed for the larger network); objective × leaves on 2024; 5 seeds | 45, CPU |
| Attention | lookback {24, 48} × LR {3e-4, 1e-3, 3e-3}; 5 seeds; self-only control | 75, GPU |
| Blend | weighted mean of LightGBM and attention ensembles, weight w ∈ {0, 0.1, …, 1} per horizon chosen on 2024 | none |

Training recipe, seeds (11, 23, 37, 51, 79) and checkpoint rules are unchanged from v1/v2.

## What 2025 will answer (fixed now)

1. **Primary:** does the best v3 model, the **blend**, beat the **Bengaluru model** (original graph, 5-seed ensemble) on 2025? Paired MAE difference, 7-day block bootstrap CI, sign-flip p, Holm across the 5 horizons.
2. **Replication:** does the Bengaluru model beat the best validation-chosen baseline on 2025 (v1 verdict rule, including 5/5 seeds)?
3. LightGBM vs Bengaluru model; attention vs Bengaluru model; attention vs self-only; blend vs ridge.
4. RQ1–RQ3 on the larger network (graph controls, daily lag, wind penalty), each in its own Holm family, as in v1.

Labels as before: "A better" = CI below 0 and Holm p < 0.05; "B better" = the reverse; otherwise inconclusive.

## Steps

1. **Inventory** every LAQN site with PM2.5 in 2021–2026 (metadata and coverage only). Add the new sites to `pipeline/config.json`.
2. **Pull and clean**: LAQN for the new sites; process the 2025 ERA5 file (2026 when it arrives); rebuild the cleaned dataset with `london/update.sh`. CPU, mostly network wait.
3. **Network and arrays**: write `results/protocol_v3/network.csv` from masks; build `london_v3_causal_arrays.npz` (2021–2025) with 2021–23 statistics; extend `context.py` to v3 paths and splits. Tests for causality and the 2025 lock.
4. **Baselines on 2024**, then the GPU campaign (Bengaluru stages, then attention) and LightGBM on CPU in parallel. The GPU is shared; with about 45–50 nodes, fits take roughly twice as long as v1, so about **8–10 hours** of GPU time, restart-safe.
5. **Selection**: write, commit and push `VALIDATION_SELECTION.json` (all choices, all checkpoint hashes, the blend weights, the scored 2025 station list).
6. **Score 2025 once**; analysis; `notebooks/03_london_all_data.ipynb` with code, explanations and live progress, as for 01 and 02; experiment log.
7. **2026 provisional** secondary when its ERA5 arrives, labelled provisional.

## Risks

* Many new sites are short or gappy. Masks handle missing inputs, but sites that start late add little training signal.
* 2025 still has fewer valid hours than earlier years; the CI will be wider than for 2024.
* All models use retrospective weather, so results are "with perfect weather", as in v1 and Bengaluru. (Checked after the test: see below.)

## Addition after the test: forecast weather (2026-12-07)

Added at Tejas's request as a sensitivity check, not a replacement. Written after the 2025 ERA5 scoring, so it is reported as an addition.

* **Inputs.** ECMWF IFS 0.25° forecasts archived by Open-Meteo (CC BY 4.0), same 12 grid points, bilinear to stations as ERA5. `ifs_stitched`: each hour from the latest run (lead 0–6 h). `ifs_day1`: from the previous day's run (lead 24–30 h). Only the six weather channels (and the wind used by the penalty masks) change. Per-station mean IFS−ERA5 offset on 2024-03..12 removed, except precipitation. Built by `model/forecast_weather.py`; hashes in `results/protocol_v3/london_v3_weather_*.json`.
* **Procedure.** Frozen models, same scored pairs, no refit or reselection: `LONDON_WEATHER=<name>` with `score_test.py`, `baselines.py`, `lgbm.py`, `compare_v2.py predict/analyze`, `analyze.py` (outputs named `*_test_<name>`), then `model/weather_sensitivity.py`.
* **Result.** Change vs ERA5 is at most about +1.3% (Bengaluru model, 6 h); the blend loses 0–0.9%. The primary comparison (blend better than the Bengaluru model at all horizons) and the replication verdict (Bengaluru model better than ridge at 1–12 h) hold under both forecasts. Attention vs the Bengaluru model at 24 h becomes inconclusive.

## Addition after the test: explainability (2026-12-07)

Integrated Gradients (neural models), TreeSHAP (LightGBM) and permutation importance (all) on 384 random 2025 issue hours, frozen 5-seed models (`model/explain_v3.py`, `results/protocol_v3/explainability.md`). The station's own recent PM2.5 carries about half of every model's accuracy; wind is the most useful weather input. The ST-PIGNN passes no information between stations because its GINEConv edge feature is raw distance in metres, which swamps the messages; this explains the RQ1 result. The attention model does use other stations (scrambling them raises MAE by 52% at 1 h, 6% at 24 h).

## Addition after the test: terrain (2026-12-07)

Terrain-aware variants of all three v3 models (ST-PIGNN edges, attention pair bias, LightGBM upwind features), each against shuffled-terrain and no-terrain controls, selected on 2024 and checked on 2025 post-test. Real terrain never beats shuffled terrain; the v3 blend stays the final model. Scaled ST-PIGNN edges improve 1–3 h. Details: `docs/TERRAIN_STUDY.md`; tables `results/protocol_v3/terrain_{validation,test}.md`.
