# Capstone Project: Complete Record

**A Cross-Scale Geospatial Logic for Real-Time Urban Toxicity Orchestration to Aid Healthy Navigation for Vulnerable Commuters**

Team 17, Department of Computer Science and Business Systems, NMIT Bengaluru: Mounanjali L (1NT23CB033), Punati Hitesh (1NT23CB041), Tejas V K (1NT23CB058), Tharun P (1NT23CB059). Guide: Dr Vasanthakumar G U.

Repository: https://github.com/svmtejas84/Capstone. Compiled on 7 December 2026 from the repository, the frozen research record (`bangalore/final_blr_results/`), the London logs (`london/logs/`) and the Phase-2 report.

## How this document is organised

| Part | What it covers |
|---|---|
| **A. Final models and results** | The final models in each city, their accuracy, what explains them, the main findings and their limits. Read this first. |
| B. Purpose and system | The problem, objectives, repository layout, data, the application (backend and frontend), hardware. |
| C. Every model and why it exists | A catalogue of every model, baseline and control we built, with its purpose and outcome. |
| D. Methods | The rules that make the numbers trustworthy: issue-time causality, residual anchor, seeds, statistics, test locks. |
| E. Full history | From the Phase-1 prototype to the London replication, round by round. |
| F. Logs, results and reproduction | Where every log, result and script lives, and the commands to reproduce the main results. |
| G. Deliverables and open items | Reports produced and what remains. |

Units: PM2.5 in µg/m³; MAE is mean absolute error, lower is better. Horizons are 1, 3, 6, 12 and 24 hours ahead. "Holm p" is a p-value corrected for multiple comparisons within its family.

---

# Part A. Final models and results

## A1. The short version

The project forecasts hourly PM2.5 at air-quality monitoring stations 1 to 24 hours ahead, and uses those forecasts to drive a dose-aware routing prototype. Two cities were studied with the same strict, leakage-free methods.

* **Bengaluru (the original study).** The final model is the **ST-PIGNN with a daily-lag input**: a small graph neural network (two GINEConv layers and a GRU) on a 15-station graph. On the Bengaluru test period it reaches MAE 10.58, 12.81, 14.11, 14.94 and 13.92 µg/m³ at 1, 3, 6, 12 and 24 h, the best of 15 compared models at 1, 3 and 24 h. Same-hour-yesterday ties it at 6 h and beats it at 12 h. This test period had been looked at in earlier rounds, so these results are exploratory.
* **London (independent replication, the only untouched test).** Trained on 2021–2023, every setting chosen on 2024, and 2025 scored once. The Bengaluru model replicates: it beats the best simple baseline (ridge regression) at 1–12 h. The best model is a **blend of LightGBM and a cross-station attention network**. It scores MAE 2.136, 2.794, 3.322, 3.848 and 4.354 µg/m³ and beats the Bengaluru model at every horizon by 3–9% (Holm p = 0.0005). With real archived weather forecasts in place of ERA5 reanalysis, every model loses at most about 1% and every conclusion holds.
* **Journal study, 2026 (protocol v4, new).** A second untouched test in both cities: London 1 Jan – 31 Oct 2026 and Bengaluru 1 Apr – 22 Dec 2026. Every setting was frozen on validation before 2026 was read, and 2026 was scored once. The candidates were ST-PIGNN v2 (scaled transport edges plus transport-biased all-station attention) and a hybrid that adds a v2 correction to LightGBM. Neither beat the strongest baseline. London: the LightGBM + attention blend wins at 1–3 h and ties at 6–24 h (v2 alone 1.896 against 1.902 at 1 h, a tie). Bengaluru: the hybrid equals LightGBM. The published spatio-temporal GNNs (DCRNN, Graph WaveNet) lose to LightGBM and to the hybrid at every horizon in both cities. The 2025 ordering replicates. Details: `london/docs/PROTOCOL_V4_RESULTS.md`.
* **Explainability (new).** Integrated Gradients, TreeSHAP and permutation tests show what drives the models. Every final model relies mainly on recent PM2.5 at the station itself, which accounts for about half of its accuracy, and wind is the most useful weather input. The Bengaluru model passes no information between stations: its graph layers receive raw distances in metres, which swamp the neighbour signal. That explains why its graph never beat a randomly rewired one in either city. The London attention model does use other stations, mostly at 1–3 h.
* **Terrain (new).** Elevation used to enter the models only as one fixed number per station. Real terrain between stations is now modelled in every final model, in both cities: height difference, ridge barriers, and whether the wind pushes air uphill or downhill, hour by hour. It does not improve station forecasts. Real terrain is never better than the same terrain shuffled across stations, so the final models are unchanged. Two things did change. Scaling the graph's edge input properly lets the London ST-PIGNN use its neighbours, cutting its 1 h error by 0.076 µg/m³. And routing is now slope-aware: a flat-ground dose model under-counts what walkers and cyclists inhale by 12–14%.
* **What is validated and what is not.** Station forecasting is validated. Street-level concentrations, exposure reduction from routing, and the live API using the corrected model are demonstrations or open work, not validated results. Earlier headline numbers (global MAE 53.14, violation rate 1.404%) came from a leaky pipeline and are withdrawn.

## A2. The final models

| City | Model | Role | Status |
|---|---|---|---|
| Bengaluru | ST-PIGNN + daily lag (12 h window, original 60-arc graph, no penalty), 5-seed ensemble | Final research forecaster | Frozen in controlled validation V5 |
| London | Blend: w·LightGBM + (1−w)·attention, w chosen per horizon on 2024 (0.1, 0.3, 0.6, 0.4, 0.4) | Most accurate model | Frozen in protocol v3, tested once on 2025 |
| London | ST-PIGNN (the Bengaluru model, same recipe) | Replication of the Bengaluru model | Frozen in protocol v3 |
| Both | Ridge regression on lags and weather | Strongest simple baseline, the comparator for "does the model work?" | Fitted on training data only |
| Application | Legacy road-graph checkpoint (`citywide_stpignn_best.pt`) with persistence fallback | Serves the live API today | Pre-audit model; connecting the corrected model is open work |

### ST-PIGNN architecture (both cities)

| Component | Setting |
|---|---|
| Graph | Each station linked to its 4 nearest neighbours (Bengaluru: 15 stations, 60 directed arcs; London v3: 42 stations, 168 arcs). The edge attribute is the arc length in metres. |
| Inputs per station-hour | Bengaluru: 18 channels (13 environmental, 1 "delayed PM2.5 was imputed" flag, 4 cyclic calendar). London: 21 channels (PM2.5, PM10 and NO2 each as value/valid/age, 6 ERA5 weather channels, elevation, 1 missing flag, 4 calendar). The daily-lag variant adds 3 channels on the last row (PM2.5 24 h before the target if it was genuinely observed before issue, a genuine flag and its age). |
| Spatial encoder | Linear input layer, then 2 GINEConv layers with LayerNorm, ReLU, dropout and a residual connection, applied at every hour |
| Temporal encoder | 1 GRU over a 12-hour window, hidden width 64, dropout 0.1 |
| Output | Change from the last observed PM2.5 (the anchor), in standardised log1p space, converted back to µg/m³ |
| Parameters | 43,393 (43,585 with daily lag) |
| Loss | Masked MSE on observed targets, plus an optional λ·R_D wind-direction penalty, ramped over 5 epochs |
| Training | AdamW, batch 512, weight decay 0.01, gradient clip 0.3, up to 30 epochs, patience 5, best validation MAE from epoch 10, 5 fixed seeds (11, 23, 37, 51, 79). The reported model is the mean of the five seeds' predictions. |

The wind-direction penalty applies to arcs i → j within ±37.5° of the downwind direction: R_D = Σ m_ij · [max(0, (ŷ_j − ŷ_i)/s_p · sigmoid(d_ij/1000))]² / max(1, Σ m_ij). It is a concentration-ordering heuristic. It is not a Gaussian plume model and does not conserve mass.

### London LightGBM

One gradient-boosted tree model per horizon, with 84 features. The features are the 16 channels at the issue hour, PM2.5 lags 0–23 h, PM10 and NO2 lags, rolling mean/SD/min/max/count over 6 and 24 h, the same hour yesterday and two days ago, the network median, the 4-nearest-neighbour mean, 6-hour weather means, calendar fields and the station identity. Missing values stay missing (NaN), and nothing is imputed. The target is the same anchor residual as the neural models. Objective {l2, l1} × leaves {31, 127} were chosen on validation, and the number of trees by early stopping on validation MAE. There are 5 seeds.

### London attention model

Each station's lookback window (24 or 48 h, chosen on validation) goes through a linear projection plus a learned station embedding. A GRU shared by all stations summarises it. Two transformer layers (4 heads) then let every station attend to every other station. The head's last layer starts at zero, so the untrained model equals persistence. It has 99,009 parameters. A "self-only" control masks attention so each station sees only itself.

## A3. Bengaluru results (controlled validation V5)

Every model is scored on the same 14,583 observed station-hours per horizon. The test runs from 23 September 2025 to 28 March 2026, with 11 stations having labels. Neural rows are 5-seed ensembles. The test period had been examined in earlier rounds, so the results are exploratory.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| Station training mean | 20.96 | 20.96 | 20.96 | 20.96 | 20.96 |
| Climatology (hour × weekday) | 21.47 | 21.47 | 21.47 | 21.47 | 21.47 |
| Persistence | 11.39 | 14.57 | 17.30 | 19.16 | 14.97 |
| Same-hour-yesterday | 14.13 | 14.13 | 14.13 | **14.13** | 14.97 |
| Weather ridge | 11.74 | 14.54 | 16.60 | 17.42 | 15.39 |
| MLP | 11.00 | 13.66 | 15.79 | 16.10 | 14.38 |
| TCN | 10.93 | 13.65 | 15.80 | 15.64 | 14.44 |
| GRU only (no graph) | 11.15 | 13.71 | 15.73 | 16.16 | 14.76 |
| Vanilla GCN | 11.53 | 14.63 | 17.53 | 19.42 | 14.92 |
| ST GRU-GCN | 11.53 | 14.65 | 17.42 | 19.33 | 15.00 |
| Adaptive-graph ST model | 10.97 | 14.50 | 16.01 | 17.18 | 14.33 |
| ST-PIGNN, 12 h window | 10.90 | 13.67 | 15.49 | 15.38 | 14.30 |
| **ST-PIGNN + daily lag (final)** | **10.58** | **12.81** | **14.11** | 14.94 | **13.92** |

R² of the final model is 0.41, 0.27, 0.20, 0.17 and 0.34. The test period is a polluted post-monsoon winter: mean PM2.5 rose from 25.0 in validation to 44.4 in test, with a target SD of 37.1.

* **Daily lag:** improves every horizon by 0.31, 0.85, 1.39, 0.44 and 0.39 µg/m³, with all five seeds agreeing and every 95% CI excluding zero.
* **Graph topology:** the original graph beats self-loops at every horizon, most at 12 h (−0.89, CI −1.11 to −0.68). A degree-preserving random rewiring does as well, and is slightly better at 3, 6 and 24 h.

| Graph (12 h window) | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| Original 60-arc graph | 10.90 | 13.67 | 15.49 | 15.38 | 14.30 |
| Self-loops only | 10.91 | 13.78 | 15.69 | 16.27 | 14.67 |
| Degree-preserving rewired | 10.92 | 13.66 | 15.48 | 15.39 | 14.27 |

* **Wind penalty** (6 h, each family's λ chosen on validation): actual wind 15.37, no penalty 15.49, within-month shuffle 16.63, full shuffle 16.51, reversed 16.32, constant north 15.69, Laplacian 16.33. The 0.13 gain over no penalty is not significant (CI −0.42 to +0.10, 3/5 seeds). The controls were selected at larger strengths, so beating them does not show that true wind direction is what helps.

![Daily-lag information: MAE by horizon and paired improvement with 7-day block 95% CIs](bangalore/final_blr_results/controlled_validation_v5/figures/F2_lag_information.png)

![Graph topology controls across horizons](bangalore/final_blr_results/controlled_validation_v5/figures/F1_graph_topology.png)

![Six-hour validation-selected wind-penalty comparison](bangalore/final_blr_results/controlled_validation_v5/figures/F3_regularizer_grid.png)

## A4. London results (protocol v3, clean 2025 test)

The data are LAQN ratified hourly PM2.5, PM10 and NO2 with ERA5 weather. Of 71 sites, 42 form the network. Training is 2021–2023 and validation (all choices) is 2024. The selection file was committed and pushed (`e8921b9`) before any 2025 value was read, and 2025 was scored once. 13 stations are scored, giving 107,571 paired station-hours per horizon.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| Station training mean | 5.443 | 5.443 | 5.443 | 5.443 | 5.443 |
| Climatology | 5.207 | 5.207 | 5.207 | 5.207 | 5.207 |
| Same-hour-yesterday | 5.198 | 5.198 | 5.198 | 5.198 | 5.280 |
| Persistence | 2.641 | 3.371 | 4.077 | 4.779 | 5.280 |
| Ridge | 3.169 | 3.453 | 3.988 | 4.355 | 4.558 |
| ST-PIGNN (Bengaluru model) | 2.343 | 2.942 | 3.489 | 3.975 | 4.502 |
| ST-PIGNN + daily lag | 2.334 | 2.911 | 3.445 | 3.976 | 4.474 |
| LightGBM | 2.225 | 2.795 | 3.339 | 3.877 | 4.351 |
| Attention across stations | 2.141 | 2.859 | 3.430 | 3.921 | 4.452 |
| **Blend (LightGBM + attention)** | **2.136** | **2.794** | **3.322** | **3.848** | **4.354** |

Paired comparisons (A − B in MAE, 7-day block bootstrap CI, Holm within each family):

| Comparison | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| **Blend − Bengaluru model (primary)** | −0.207 | −0.148 | −0.167 | −0.127 | −0.148 |
| Bengaluru model − ridge (replication) | −0.826 | −0.510 | −0.499 | −0.380 | −0.056 (inconclusive) |
| LightGBM − Bengaluru model | −0.117 | −0.148 | −0.150 | −0.099 | −0.151 |
| Attention − Bengaluru model | −0.201 | −0.084 | −0.059 (inc.) | −0.055 (inc.) | −0.049 |
| Blend − ridge | −1.033 | −0.659 | −0.666 | −0.507 | −0.204 |

All entries are significant (Holm p ≤ 0.03, CI excluding 0) unless marked inconclusive.

* **RQ1, does the graph help?** No. The real graph does not beat self-loops at any horizon, and a rewired graph is slightly better at 6 h (+0.012, Holm p = 0.001).
* **RQ2, does the daily lag help?** A little: −0.032, −0.044 and −0.028 at 3, 6 and 24 h (about 1%).
* **RQ3, does the wind penalty help?** Not reliably. Real wind beats constant-north and within-month-shuffle masks by 0.01–0.02, but it does not beat the other controls or no penalty (−0.017, Holm p = 0.06).
* **Attention vs its self-only control:** other stations help only at 1 h.

**Forecast weather (an addition).** The frozen models were rescored on 2025 with archived ECMWF IFS 0.25° forecasts (Open-Meteo) in place of ERA5. Two versions were used: the latest run, and the previous day's run. Blend MAE was 2.142/2.803/3.351/3.876/4.351 with the latest run and 2.146/2.805/3.349/3.871/4.348 with the previous day's run. No model loses more than 1.3%, and every conclusion holds. The one exception: attention vs the Bengaluru model at 24 h becomes inconclusive.

London earlier protocols, for context:
* **v1 (2024 test, 21 stations):** the Bengaluru model beat ridge at all five horizons (−0.10 to −0.23, Holm p = 0.0005, 5/5 seeds). Graph, daily lag and wind penalty were all inconclusive.
* **v2 (2024, post-test):** LightGBM beat v1 at 1–6 h and attention at 1–3 h.

## A4b. Protocol v4: the 2026 journal test (both cities)

Pre-registered in `london/docs/PROTOCOL_V4.md`, with amendment 1 (Bengaluru 2026 data) and amendment 2 (the hybrid, added after validation round 1). Two development rounds were run on validation only. The selection was frozen in commit 8f34470, and 2026 was scored once. MAE in µg/m³, 5-seed ensembles:

| 2026 test | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| London, hybrid ST-PIGNN v2 (primary) | 1.961 | 2.470 | 2.865 | 3.277 | 3.693 |
| London, ST-PIGNN v2 alone | 1.896 | 2.427 | 2.879 | 3.435 | 3.808 |
| London, LightGBM + attention blend (best baseline) | 1.902 | 2.414 | 2.856 | 3.289 | 3.668 |
| London, Graph WaveNet / DCRNN | 1.992 / 2.067 | 2.542 / 2.597 | 2.977 / 3.028 | 3.512 / 3.497 | 3.864 / 3.893 |
| Bengaluru, hybrid ST-PIGNN v2 (primary) | 6.175 | 7.454 | 8.210 | 8.887 | 9.552 |
| Bengaluru, LightGBM (best baseline 1–12 h) | 6.174 | 7.454 | 8.215 | 8.890 | 9.568 |
| Bengaluru, Graph WaveNet / DCRNN | 6.967 / 7.063 | 9.298 / 9.286 | 10.264 / 10.234 | 11.510 / 10.979 | 11.611 / 10.145 |

* **Primary claim** (hybrid beats the best baseline: CI < 0, Holm p < 0.05, 5/5 seeds): 0/5 horizons in London. In Bengaluru 1/5, at 24 h against the blend that validation had chosen. Against LightGBM that horizon is a tie.
* **Pre-registered claim** (v2 alone): 0/5 in both cities. In London v2 ties the blend at 1–6 h, beats LightGBM at 1 h, and beats DCRNN (1–6 h), Graph WaveNet (1–3 h) and the v1 model (1–6 h). In Bengaluru v2 overfits the 15 stations.
* **The graph:** the transport attention beats v2's local-only control only at 1 h in London. The hybrid controls (local-only, plain attention) equal the hybrid.
* **Reading:** on sparse urban PM2.5 networks, physics-informed and published spatio-temporal GNNs do not beat tuned gradient boosting. The ordering seen in 2025 held in 2026 and in the second city.

## A5. Explainability: what the final models rely on

**Why.** Earlier Captum runs in Bengaluru (`final_three_pillars/captum`, `city_scale/explainability`) covered only old v2c/v2r checkpoints on 9–18 hand-picked examples and the MLP/TCN baselines. No final model had been explained. On 7 December 2026 every final model in both cities was explained on test data.

**How** (`london/model/explain_core.py`; drivers `london/model/explain_v3.py` and `bangalore/scripts/explain_v5_final.py`):

* **Integrated Gradients** (Captum) for the neural models (ST-PIGNN, attention).
  * For each forecast station, IG integrates gradients from a baseline input (the average training window) to the real input.
  * Every input cell (lookback hour × station × channel) gets a share of the forecast change, and the shares sum to that change (completeness). The completeness error was below 0.06 in standardised units against mean total attributions of 2.7–5.4.
  * Shares are summed by input group, by lookback age and by station (own / 4 nearest / others).
* **TreeSHAP** for LightGBM: exact Shapley values (LightGBM `pred_contrib`), grouped the same way.
* **Permutation importance** for all models as a faithfulness check, in µg/m³.
  * One input group is replaced by the same group from random other issue hours. The 5-seed ensemble is rerun and the rise in MAE recorded, averaged over 3 shuffles.
  * A separate test keeps each forecast station's own inputs and swaps all other stations' inputs.
* **Samples.** London: the same 384 random 2025 issue hours for every model (about 2,500–3,000 station forecasts per horizon). Bengaluru: 384 test issue hours (about 1,400 station forecasts per horizon). Each model uses 5 seeds.

**London, rise in MAE when an input group is scrambled** (% of sample MAE, 1 / 6 / 24 h):

| Input group | ST-PIGNN | Attention | LightGBM |
|---|---|---|---|
| Station's own PM2.5 history | +65% / +63% / +46% | +74% / +66% / +46% | +58% / +68% / +48% |
| Other stations' inputs | 0% / 0% / 0% | **+52% / +24% / +6%** | +16% / +4% / −1% (network and neighbour PM2.5) |
| Wind | +7% / +12% / +4% | +5% / +14% / +5% | +5% / +14% / +5% |
| Temperature | +3% / +7% / 0% | +3% / +8% / +1% | +1% / +2% / 0% |
| Calendar (hour, weekday) | +5% / +8% / +2% | +5% / +10% / +2% | +3% / +12% / +4% |
| PM10, NO2, humidity, pressure, precipitation | 0–5% each | 0–5% each | 0–3% each |

**Bengaluru final model, rise in MAE when scrambled** (1 / 3 / 6 / 12 / 24 h):

| Input group | Rise in MAE (µg/m³) |
|---|---|
| Own PM2.5 history | +3.88 / +6.86 / +12.42 / +9.38 / +0.74 |
| Daily lag (PM2.5 24 h before target) | +0.65 / +1.46 / +2.73 / +2.68 / +1.81 (6–21% of MAE) |
| Other stations' inputs | 0.00 at every horizon |
| Every weather, co-pollutant and calendar group | at most +0.39 (≤ 3%) |

**Integrated Gradients shares** agree on the order but spread more credit to weather and calendar inputs:
* **ST-PIGNN, London:** own PM2.5 history 30–38%, wind 12–19%, pressure 4–13%, calendar 11–16%.
* **ST-PIGNN, Bengaluru:** own PM2.5 history 31–45% plus daily lag 8–18%.

IG measures how far each input moves the forecast away from an average window. Permutation measures how much accuracy depends on it. The weather inputs shift individual forecasts up and down but carry little accuracy on their own.

* About 62–78% of IG attribution falls on the last 3 hours of the window in every model.
* In LightGBM, the five strongest features at 6 h are the station's latest PM2.5, the north–south wind, the target hour, the station's PM2.5 minus the network median, and the anchor.

**What this means:**

1. **All final models are mainly persistence-plus-correction models.** The station's own recent PM2.5 accounts for about half of their accuracy at every horizon. Wind is the most useful weather input, worth about 12–14% of MAE at 3–12 h in London.
2. **The ST-PIGNN does not use its neighbours.** In both cities IG puts 100.0% of the attribution on the forecast station itself, and swapping every other station's inputs changes nothing (0.000 µg/m³).
   * The cause is in the model's input scaling. The GINEConv layers receive the raw arc length in metres as the edge feature (median 2.7 km in London, 4.5 km in Bengaluru).
   * In the first layer, the edge term of each message is about 3,800× (London) and 6,200× (Bengaluru) larger than the sending station's embedding, and 55% of message units are always switched off by the ReLU.
   * Messages therefore act as a near-constant, distance-dependent offset per station, and LayerNorm scales them away. The station's own data reaches the output through the residual path.
   * This explains why the real geography never beat a randomly rewired graph. It is also consistent with Bengaluru's "graph beats self-loops" result: self-loops have zero distance and lose that per-station offset, which would make the gain an offset effect rather than information flowing between stations.
   * The terrain study (A6) retrained the model with scaled edge features (distance in km plus hourly wind). In London this lets the graph use its neighbours: 1 h MAE falls from 2.128 to 2.051 on 2024 (5/5 seeds) and from 2.343 to 2.271 on 2025, with smaller gains at 3 h and none at 6–24 h. In Bengaluru the same change helps at 1 h but hurts at 6–12 h.
3. **The attention model does use other stations, mostly at short horizons.** Scrambling other stations raises its MAE by 52% at 1 h, falling to 6% at 24 h. This matches the self-only control result (other stations help at 1 h). Its attention weights are close to uniform and only weakly related to distance (4-nearest-neighbour weight 0.11 vs 0.095 if uniform; Spearman ρ 0.06–0.24), so it learns a network-wide signal rather than a local plume.
4. **The daily lag is genuinely used in Bengaluru** (up to 21% of MAE at 6 h), which matches its accuracy gain there.
5. **The blend** combines a model that reads the whole network (attention) with one that reads the station's own history and network summaries (LightGBM). That is a plausible reason their average beats each alone.

Tables: `london/results/protocol_v3/explainability.md` (`.json`), `bangalore/results/explainability_v5_final/explainability.md` (`.json`). Logs: `london/logs/runs/v3_explainability.log`, `bengaluru_v5_explainability.log`. The walk-through is notebook 03, section 8.

## A6. Terrain: are we modelling real hills and valleys?

**Before (audit).** Elevation entered the models only as one static number per station: SRTM in Bengaluru, and in London the Copernicus GLO-30 surface model, which includes buildings. Graph edges carried only distance. The wind-direction penalty used bearing, wind and distance, and routing treated every street as flat. Nothing modelled terrain between stations, where it matters physically: air pushed uphill slows and lifts, air drains downhill at night, and ridges block exchange.

**What was built.**
* **Bare-earth terrain.**
  * London uses the GLO-30 DSM with buildings filtered out (grey opening over about 210 m), because the Environment Agency LiDAR DTM service refuses this server.
  * Bengaluru uses SRTM.
  * Per station: ground height, plus the topographic position index (TPI) at 500 m and 2 km, which places the station in a valley or on a hill.
  * Per station pair: the height difference, the grade, and the highest ridge rising above the line between the two stations.
* **Terrain in every final model, varying hour by hour with the wind.** The key input is wind × grade: positive when the wind pushes air uphill, negative when it drains downhill.
  * ST-PIGNN (both cities): through its graph edges.
  * London attention: through a learned attention bias.
  * London LightGBM: through wind-weighted upwind features.
* **Three equal-size variants per model, 275 fits in all:**
  * no terrain;
  * real terrain;
  * shuffled terrain: real values, wrong stations. Real terrain must beat this to count.
* **Slope-aware routing.** Walking speed follows Tobler's hiking function and cycling speed a power balance. Breathing rate follows the ACSM oxygen-uptake equations.

**Results.**

| Comparison (2024 validation unless stated) | 1 h | 3 h | 6 h | 12 h | 24 h | Verdict |
|---|---|---|---|---|---|---|
| London ST-PIGNN: real − shuffled terrain | +0.001 | +0.000 | −0.017 | +0.018 | −0.005 | No difference |
| London attention: real − shuffled terrain | +0.003 | +0.008 | −0.010 | +0.009 | +0.006 | No difference |
| London LightGBM: real − shuffled terrain | +0.001 | +0.000 | −0.005 | +0.000 | −0.001 | No difference |
| Bengaluru V5: real − shuffled terrain | +0.020 | +0.021 | +0.007 | −0.009 | −0.006 | No difference |
| London ST-PIGNN: scaled edges − raw-metre edges | **−0.076** | −0.054 | +0.013 | +0.022 | −0.037 | Better at 1 h (5/5 seeds); replicated on 2025 (−0.071) |
| London: terrain blend − v3 blend | −0.002 | +0.012 | +0.000 | +0.016 | +0.014 | No improvement; v3 blend stays |

Differences are in µg/m³; negative means the first model is better.

| Routing, 300 Bengaluru trips of 2–8 km | Walking | Cycling |
|---|---|---|
| Flat model under-counts the true dose (mean / max) | 12.0% / 25.7% | 13.7% / 50.0% |
| Dose saved by the terrain-aware route (mean / max) | 0.9% / 5.3% | 4.9% / 17.3% |

**Reading.**
* Terrain does not drive station PM2.5 in these two cities, whose relief is gentle. Station ground spans 65 m in London and 120 m in Bengaluru.
* Any persistent valley effect is already in each station's own PM2.5 history, which the models lean on most.
* The final forecasting models therefore stay as they are.
* Terrain does matter for the person moving through it. Routing now accounts for slope.

Full write-up: `london/docs/TERRAIN_STUDY.md`. Tables: `london/results/protocol_v3/terrain_{validation,test}.md`, `bangalore/final_blr_results/terrain_v6/TERRAIN_RESULTS.md` and `bangalore/results/terrain_routing_effect.md`.

## A7. Main findings

1. **The forecaster works.** On London's untouched 2025 test, the Bengaluru model beats ridge by 0.83, 0.51, 0.50 and 0.38 µg/m³ at 1–12 h (Holm p = 0.0005, 5/5 seeds). It beats persistence at every horizon. At 24 h it ties ridge.
2. **In Bengaluru, the daily-lag ST-PIGNN is the best of 15 models at 1, 3 and 24 h.** It ties same-hour-yesterday at 6 h and loses to it at 12 h by 0.81.
3. **The daily lag matters a lot in Bengaluru (0.31–1.39 µg/m³) and a little in London (about 1%).** Bengaluru's inputs are mostly imputed (84.9% of 6 h training input slots), so a genuine reading from yesterday carries much more new information there.
4. **The station graph is not what makes the model work.** Real geography never beat a rewired graph in either city. In London the graph adds nothing over self-loops. Explainability shows why: with raw metre distances as edge features, the GINEConv messages carry almost no information about neighbours' readings.
5. **The wind-direction penalty is not shown to help** in either city, against fairly selected fake-wind controls.
6. **Stronger models exist.** In London a LightGBM + attention blend beats the Bengaluru model by 3–9% at every horizon on the clean test, and the gain survives real forecast weather.
7. **Every model leans on recent PM2.5 at the same station.** Weather adds a little, and cross-station information matters only at the shortest horizon (attention at 1 h).
8. **Road-level maps and routing are demonstrations, not validated results.** In station-isolated tests the spatial decoder lost to inverse-distance weighting (MAE 27.36 vs 20.15). The corrected matcher works, but its modelled dose change against the shortest route is about −0.001%.
9. **Real terrain does not improve station forecasts in either city.** It was tested in every final model against shuffled-terrain controls (A6). Slope does change routing doses, by 12–14% for walkers and cyclists, and routing now models it.
10. **A second untouched year confirms it (protocol v4, 2026).** Neither ST-PIGNN v2 nor its LightGBM hybrid beats the best baseline in either city. Published spatio-temporal GNNs lose to LightGBM everywhere (A4b).
11. **Earlier headline numbers are withdrawn.** The global MAE of 53.14 µg/m³ and the 1.404% physical violation rate came from a pipeline with target-hour leakage.

## A8. Limits on these results

* The Bengaluru test period had been examined in earlier rounds, so the original Bengaluru numbers are exploratory. The clean tests are London 2025 (v3) and 2026 in both cities (v4). London 2026 includes provisional LAQN values.
* Bengaluru labels are sparse: 7.1% of training station-hours are observed.
* Operational delays in publishing weather and station data were not measured. The forecast-weather test covers weather, but not station-data latency.
* Explainability results describe what the trained models use. They are not causal statements about the atmosphere.
* No roadside measurements exist to validate street-level concentrations or exposure.
* London terrain comes from a ground-filtered 30 m surface model, not a LiDAR terrain model. Atmospheric stability (boundary-layer height) is not yet an input. Slope-aware routing doses rest on standard physiology equations, not on measured breathing.

---

# Part B. Purpose and system

## B1. The problem

People who walk, cycle or ride open vehicles breathe faster than people in closed cars, so they inhale a larger dose of pollution on the same route. The inhaled dose is **Dose = C × RMV × t**: concentration × respiratory minute volume × time. The project uses RMV of 1.2 m³/h for walking and 3.5 m³/h for cycling. Ordinary navigation ignores this dose.

Bengaluru shows the core data problem. Its OpenStreetMap road network has 154,902 nodes, but only 15 regulatory monitors carry usable PM2.5 time series, and only 11 have labels in the final test period.

**Phase-1 problem statement:** a real-time navigation engine that treats pollution as a wind-driven wake. It would predict street-level PM2.5 with a physics-informed GNN, convert it to mode-specific dose, and route commuters through low-exposure corridors without overloading any of them.

**Refined Phase-2 problem statement:** forecast PM2.5 at each monitor 1–24 h ahead, using only information available at issue time. Measure honestly whether the station graph and a wind-direction penalty improve on strong simple baselines. Use the forecasts to drive a citywide estimate and a dose-aware, capacity-feasible routing prototype. State clearly which parts are validated and which are demonstrations.

## B2. Objectives

1. A timestamp-causal hourly dataset for the Bengaluru monitors (January 2022 to March 2026), with audited cleaning and observed/imputed flags.
2. The ST-PIGNN station forecaster at five horizons.
3. Fair evaluation: all models scored on the same pairs, with 5 seeds and block-bootstrap intervals.
4. Tests of the design choices (graph, daily lag, wind penalty) using matched controls.
5. An end-to-end system: ingestion, Redis, FastAPI, dose-aware A*, capacity-feasible matching and a React front end in Docker Compose.
6. Reproducibility: frozen protocols, hashed archives, and every score recomputable.
7. (Added) An independent replication in a data-rich city (London) with an untouched test year.
8. (Added) Explainability of the final models.

## B3. Repository structure

```
Capstone/
|-- README.md                      two-city overview
|-- CAPSTONE_PROJECT_RECORD.md     this document
|-- bangalore/                     Bengaluru research and the routing application
|   |-- FOLDER_GUIDE.md            map of the folder (start here)
|   |-- ingestion/                 live pulls, Redis publishing, data fusion
|   |-- gnn/                       application model, inference, explainability helpers
|   |-- router/                    FastAPI app (api/), edge cost, audit, rust_astar/ crate
|   |-- matcher/                   Gale-Shapley, edge-capacity allocator, capacity models
|   |-- shared/                    config, Redis client, schemas, physics constants
|   |-- src/stpignn/               corrected research models, data and evaluation code
|   |-- scripts/                   ~98 research scripts by round (_v2 ... _v2t, explain_v5_final)
|   |-- app/frontend/              React + Vite + h3-js map client
|   |-- data/                      raw/, processed/, graphs/, dem/ (mostly untracked)
|   |-- results/                   working results of rounds v2-v2j; explainability_v5_final/
|   |-- final_blr_results/         frozen, hashed research record (read-only)
|   |-- notebooks/                 production/, drafts/, results/
|   |-- docs/                      architecture, physics, model card, testing notes
|   |-- tests/                     research-code tests
|   |-- docker-compose.yml, pyproject.toml
|-- london/                        independent London replication
    |-- README.md, PROJECT_SCOPE.md
    |-- update.sh, pipeline/       one-command LAQN + ERA5 update and cleaning
    |-- scripts/                   data gates L0-L1C, D1-D3, D4 ERA5 acquisition
    |-- model/                     arrays, training, LightGBM, attention, scoring, analysis, explainability
    |-- notebooks/                 01 v1 training, 02 stronger candidates, 03 all data (v3)
    |-- docs/                      protocols v1-v3, registries, decisions
    |-- logs/                      RESUME, EXPERIMENT_LOG, DECISIONS, ACTIONS, runs/
    |-- results/                   gate reports, protocol_v1/v2/v3 tables
    |-- tests/                     data, ERA5 and protocol tests (60 tests)
```

The repository was reorganised on 5 December 2026: the former root moved into `bangalore/` with `git mv`, so paths inside it are unchanged. Run Bengaluru code from `bangalore/` and London code from the repository root.

## B4. Data

**Bengaluru stations.** CPCB regulatory monitors via the OpenAQ v3 API: 23 stations mapped, 15 carrying the forecasting series. Weather is from the Open-Meteo ERA5 archive, background air quality from CAMS, and roads from OpenStreetMap via OSMnx. The 2023 OpenAQ record is empty for every station, and this gap is documented. The causal array has 37,152 hourly rows (SHA-256 `bd08d733…`).

| Split | Period (UTC) | Hours | Observed station-hours | Coverage | Mean PM2.5 |
|---|---|---|---|---|---|
| Train | 2022-01-01 to 2025-06-29 | 30,624 | 32,638 | 7.1% | 34.1 |
| Validation | 2025-07-01 to 2025-09-21 | 1,992 | 7,203 | 24.1% | 25.0 |
| Test | 2025-09-23 to 2026-03-28 | 4,488 | 14,583 | 21.7% | 44.4 |

**Bengaluru road graph.** 154,902 nodes and 393,089 raw directed OSM edges, which become 424,550 message-passing arcs after self-loop removal, reverse arcs and deduplication. It is one connected component, projected to UTM 43N, with SRTM elevation at every node.

**London.** LAQN ratified hourly PM2.5, PM10 and NO2. A 2016–2025 archive of 541 verified partitions was acquired first. ERA5 single-level reanalysis from the Copernicus CDS provides per-site u10, v10, temperature, humidity, pressure and precipitation (70/70 months, 2021 to October 2026).

| London protocol | Stations (network / scored at test) | Train | Validation | Test | Array |
|---|---|---|---|---|---|
| v1 | 21 / 21 | 2021–2022 | 2023 | 2024 (once) | 35,064 h × 21 × 16, SHA `940122ce…` |
| v2 | same as v1 | same | same | 2024 (post-test) | same as v1 |
| v3 | 42 / 13 (25 scored on 2024) | 2021–2023 | 2024 | 2025 (once) | 43,824 h × 42 × 16, SHA `06d28ca5…` |

v3 observed targets: train 771,330, validation 214,866, test 131,389.

## B5. The application system

| Layer | Implementation |
|---|---|
| Ingestion | `ingestion/ingestor.py` pulls Open-Meteo and AQICN every 15 minutes and publishes to Redis streams `weather:live`, `airquality:live` and `sensors:live`. A second loop refreshes graph toxicity every 5 minutes. |
| Fusion | `ingestion/data_fusion.py`: inverse-distance weighting from sensors to edge midpoints, with a wind factor |
| Inference | `gnn/stpignn_inference.py` predicts edge PM2.5 for route subgraphs with the legacy checkpoint `citywide_stpignn_best.pt`, falling back to persistence |
| Dose | `router/edge_cost.py` with RMV from `shared/physics_config.py` (walking 1.2, cycling 3.5 m³/h). It is slope-aware (`router/terrain_cost.py`): SRTM grades from `gnn/graph_builder.attach_elevation` change walking and cycling speed (Tobler; power balance) and breathing rate (ACSM). |
| Routing | `router/api/routes.py`: NetworkX A* on a dose-weighted graph, up to 3 candidates. A standalone Rust A* crate is in `router/rust_astar/`. |
| Allocation | `matcher/gale_shapley.py` (route-level batch matching) and `matcher/edge_capacity_da.py` (deferred acceptance with directed-edge quotas) |
| Audit | `router/stake_audit.py` hashes each recommended route into a Redis audit log, readable at `GET /audit/{stake_hash}` |
| API | FastAPI: `POST /route`, `GET /plume`, `GET /health`, `GET /audit/{stake_hash}` |
| Deployment | `docker-compose.yml`: redis (6379), api (8000), ingestion, frontend (5173). Training runs on the V100 host. |

**A route request, step by step:**
1. Ingestion keeps the Redis streams fresh.
2. The client sends `POST /route` with origin, destination, mode and an optional departure time.
3. The API updates edge toxicity, predicts edge PM2.5 (persistence fallback), and applies optional per-zone scalers.
4. Edge weights become inhaled dose, and A* returns up to three candidates.
5. Gale-Shapley and the edge-capacity allocator assign corridors.
6. The chosen route is hashed into the audit log.
7. The JSON response returns candidates, dose, the assigned corridor and an optional explanation.

### Frontend (as reported by the team in the Phase-2 report)

The interface is a React 18 single-page application built with Vite 5 and TypeScript. React Router serves seven views under a shared shell with navigation, responsive layout and theming. (The repository copy in `bangalore/app/frontend` holds the earlier component set: `RoutePanel`, `PlumeMap`, `EquilibriumViz`, `AuditViewer`, `AgentSim`, with React 18, Vite 5 and h3-js.)

| Page | Responsibility | Main elements |
|---|---|---|
| Home | Entry point and overview | Project context, Bengaluru focus, entry to route planning |
| Navigate | Dose-aware route planning | Origin/destination, travel mode, departure time, map routes, candidate metrics |
| Insights | Route and exposure analysis | Candidate comparisons, distance-versus-dose charts, score breakdown |
| Environment | Current environmental view | Pollution overlay, H3 hexagons, plume status, legend, statistics |
| Equilibrium | Capacity-aware allocation | Commuter inputs, assigned corridors, allocation status, capacity |
| Audit | Route record verification | Stake-hash lookup and returned audit record |
| How It Works | System explanation | Data sources, ingestion, forecasting, dose routing, matching, API flow |

| Technology | Use |
|---|---|
| React 18, TypeScript, Vite 5 | Components, typed API handling, dev server and production bundle |
| React Router | Seven client-side routes |
| MapLibre GL JS | Base map, route geometry, overlays, map controls (no paid Mapbox token) |
| h3-js | Hexagonal aggregation for the Environment view |
| Recharts | Candidate comparison and trade-off charts |
| Lucide React, Motion | Icons and transitions |

The browser talks only to FastAPI over JSON REST, never to Redis, workers or the model. The endpoints it uses:
* `GET /health` for service status.
* `GET /plume`, polled, for the concentration field and timestamp.
* `POST /route` for up to three candidates with dose, the corridor and an optional explanation.
* `GET /audit/{stake_hash}` for the stored audit record.

Other implementation details:
* The API base URL comes from `VITE_API_BASE_URL`.
* Coordinates are converted at the boundary: the API uses [lat, lon] and MapLibre uses [lon, lat].
* The latest route is kept for the session in `sessionStorage` under `utn_latest_route`.
* The client shows the backend's dose and concentration as separate quantities and never recomputes dose in the browser.
* Road-level values are labelled as estimates.

The team's browser acceptance checks all passed: production build, navigation across all seven views, Navigate, Environment, Equilibrium, Audit, theming and a 390 px mobile layout, and failure states.

**Known gaps:**
* The live API still serves the pre-audit road-graph checkpoint, not the corrected station model.
* The Rust crate is not called by the API.
* On the server's Python 3.9, 79 of 81 tests pass. The 2 `/route` test failures come from a Python 3.10+ feature (`zip(strict=)`), and the project targets Python 3.11.

## B6. Hardware and tools

* **Hardware:** NVIDIA Tesla V100-PCIE 32 GB on a shared JupyterHub server.
* **ML and graphs:** PyTorch 2.8 (CUDA 12.8), PyTorch Geometric 2.6.1, LightGBM, Captum 0.8.
* **Data and geospatial:** OSMnx, NetworkX, pandas/Parquet, cdsapi, Open-Meteo APIs.
* **Services:** FastAPI, Redis 7, React/Vite, Docker Compose.
* **Quality:** pytest, ruff.

---

# Part C. Every model and why it exists

| Model | Where | Purpose | Outcome |
|---|---|---|---|
| Station training mean | both | Floor: knows only each station's average | Worst everywhere (BLR 20.96, LDN 5.44) |
| Climatology (hour × weekday) | both | Tests whether daily/weekly cycles alone forecast PM2.5 | No better than the mean |
| Persistence | both | "Tomorrow equals now": the standard short-horizon baseline | Strong at 1 h, weak beyond 6 h |
| Same-hour-yesterday | both | Captures the daily cycle with yesterday's reading | Best Bengaluru model at 12 h (14.13) |
| Ridge regression (lags + weather) | both | Strongest simple statistical baseline; the comparator for "does the model work?" | Beaten by the ST-PIGNN at 1–12 h in London |
| Ordinary kriging / IDW | Bengaluru | Spatial interpolation baselines for unmonitored locations | IDW beat the learned decoder (20.15 vs 27.36) |
| MLP, TCN | Bengaluru | Non-graph neural baselines (no spatial structure) | Close to ST-PIGNN; no TCN contrast survived Holm |
| GRU only | Bengaluru | ST-PIGNN without the graph | ST-PIGNN better at 3–12 h |
| Vanilla GCN, ST GRU-GCN | Bengaluru | Standard graph baselines without edge features | Clearly worse than ST-PIGNN |
| Adaptive-graph ST model | Bengaluru | Learns its own adjacency instead of a fixed k-NN graph | Between GCNs and ST-PIGNN |
| ST-PIGNN, 12 h window, no penalty | both | The core forecaster | Beats ridge in London 2025 at 1–12 h |
| ST-PIGNN + wind penalty (actual wind) | both | Tests whether the concentration-ordering physics prior helps | Not shown to help |
| Penalty controls: within-month shuffle, full shuffle, reversed, constant north, Laplacian | both | Fake-physics controls: if real wind is meaningful, it should beat them | Real wind not reliably better |
| ST-PIGNN self-loops | both | No-graph control with the same architecture | Worse than the real graph in Bengaluru, no different in London |
| ST-PIGNN rewired (degree-preserving) | both | Tests whether the specific geography matters | As good as the real graph in both cities |
| ST-PIGNN + daily lag (lag24) | both | Adds a causal same-hour-yesterday reading | Final Bengaluru model; about 1% gain in London |
| Lag24 × self-loops / rewired | both | Graph test with the daily lag held fixed | Real graph slightly better in Bengaluru at 6 h; nothing in London |
| Lookback 36 h | Bengaluru | Longer window instead of the daily lag | Helps at some horizons, costs 3× more compute |
| Conformal intervals, Group-DRO | Bengaluru (v2h) | Uncertainty and worst-station robustness | Conformal undercovered; Group-DRO lost to ridge |
| Legacy road-graph PI-GNN (64 K-means partitions, hinge loss) | Bengaluru (Mar–Jun) | Original Phase-2 citywide model | Withdrawn after the leakage audit; still serves the live API |
| Compact spatial decoder (1,249 parameters) | Bengaluru (v2r) | Expands station forecasts to road nodes | Runs citywide in 1.1–1.3 s per step, but loses to IDW at held-out stations |
| RGDR (road-graph diffusion) | Bengaluru (v2r) | Diffusion-based road estimates | Stopped at feasibility (2.48% edge mass retained) |
| LightGBM | London | Strongest standard tabular model; tests whether "nonlinear use of lags and weather" explains the neural gain | Beats the Bengaluru model at every 2025 horizon |
| Attention across stations | London | Learns which stations to look at instead of a fixed graph | Best single model at 1 h |
| Attention self-only | London | Control: the same model without cross-station attention | Other stations help only at 1 h |
| Blend (LightGBM + attention) | London | Combines two different error patterns | Best London model at every horizon |
| Terrain variants (no terrain / real / shuffled) of ST-PIGNN, attention, LightGBM and Bengaluru V5 | both | Test whether real terrain between stations (height difference, ridges, wind × grade) improves forecasts | Real terrain never beats shuffled terrain; scaled ST-PIGNN edges help at 1 h in London |
| Slope-aware dose (`router/terrain_cost.py`) | app | Uphill slows walkers and cyclists and raises their breathing rate | Flat model under-counts dose by 12–14% |
| Dose-aware A* (Python, Rust) | app | Shortest-dose routes with mode-specific RMV | Works as software |
| Gale-Shapley; edge-capacity deferred acceptance | app | Spread commuters over corridors without exceeding capacity | Corrected matcher admits all 252 requests; dose change about −0.001% |

---

# Part D. Methods that make the numbers trustworthy

* **Issue-time rule.** The forecast for target hour T at horizon h is issued at c = T − h. Inputs are rows c − L + 1 … c. Pollutant values in row c come from c − 1 or earlier, and the anchor and daily lag must be strictly before c. Bengaluru weather is the archive record stamped c − 30 min. Every horizon is checked by a verification script, and future-mutation tests confirm that changing a post-issue value cannot change a forecast.
* **Residual anchor.** Models predict the change from the last observed PM2.5 in standardised log1p space. This is stable with sparse inputs, and an untrained model equals persistence.
* **Same pairs for everyone.** Every method is scored on identical (hour, station) pairs per horizon.
* **Seeds and ensembles.** There are 5 fixed seeds per condition, and the reported model is the mean of the five predictions. Seed agreement ("5/5 seeds better") is reported alongside.
* **Statistics.**
  * Paired MAE differences.
  * 95% CIs from 2,000 seven-day moving-block bootstrap resamples, which respect autocorrelation.
  * p-values from seven-day block sign-flip tests.
  * Holm correction within each pre-declared comparison family.
  * Labels: "A better" means the CI is below 0 and Holm p < 0.05; otherwise "inconclusive".
* **Validation-only selection and a test lock.**
  * All choices are written to a `VALIDATION_SELECTION.json` with checkpoint hashes. These cover learning rates, λ, lookbacks, tree settings, blend weights and the scored stations.
  * The selection file is committed (and for London v3 pushed) before the test is read.
  * The code refuses to load the test split until that file exists.
  * Any score obtained after a test was used is labelled post-test.
* **Normalisation** statistics come from training data only.
* **Restart-safe training.** Every fit writes `COMPLETE.json` with checkpoint and array SHA-256 hashes, and scoring re-checks them.

---

# Part E. Full history

## E1. Timeline

| Period | Commits | What happened |
|---|---|---|
| Semester VI (to Feb 2026) | — | Phase-1 proof of concept: live environmental component, PI-GNN on sub-graphs, Gale-Shapley matcher, Rust A*; synopsis report |
| March 2026 | 23 | Data automation pipeline, physics configuration (Pasquill classes, EPA RMV), first ST-PIGNN, documentation |
| April 2026 | 18 | Training on the V100, notebooks, two-wheeler mode |
| May 2026 | 12 | Scaler evaluation, persistence leakage fix, routing fixes, Python 3.9 compatibility |
| June 2026 | 4 | Explainability on the legacy model, 64-cluster evaluation, macro metrics (the later-withdrawn MAE 53.14) |
| August 2026 | 1 | Capacity-aware toxicity routing |
| October 2026 | 56 | Audit of the canonical notebook; cleaned targets; rounds v2–v2j |
| November 2026 | 158 | Rounds v2k–v2t; controlled validation V3, V4, V5; London data gates and ERA5 acquisition |
| December 2026 | 33 (to 7 Dec) | Repository reorganisation; Phase-2 report; London protocols v1, v2, v3; forecast-weather test; explainability of the final models |

## E2. Phase-1 proof of concept (Semester VI)

The Phase-1 system had four parts:
* A Live Environmental Component fused Sentinel-5P/CAMS, ERA5 wind and OpenAQ station data.
* A PI-GNN, described as a Gaussian plume model with urban-canyon corrections, predicted road toxicity.
* A Gale-Shapley matcher spread commuters across green corridors.
* A Rust/WASM A* router used mode-specific inhalation rates.

It ran on cached data and small sub-graphs (for example the Hebbal flyover).

## E3. The original Phase-2 pipeline (March–June 2026)

The first full-city model was a 16-channel GINE–GRU over 64 K-Means road partitions, in `notebooks/production/stpignn_v1.ipynb` and `evaluated_wind_advection.ipynb`. It used a directional hinge loss and FP16 mixed precision. It reported:
* global MAE 53.14 µg/m³ and RMSE 89.11;
* a "physical violation rate" of 1.404%;
* Integrated Gradients feature rankings.

The earlier Phase-2 report used these numbers.

## E4. The audit (October 2026)

A line-by-line audit of the canonical notebook found these problems:
* target-hour pollutant values in the inputs;
* station histories copied across road nodes, so most "road" targets were not real observations;
* a timeline that could wrap around;
* 7,134 cross-partition arcs dropped by the partitioning;
* an "elevation" channel that was a synthetic proxy of UTM northing;
* a "physics" term that was an endpoint hinge with no time derivative, flux, emissions or mass balance;
* a benchmark against an untrained baseline.

The headline numbers were withdrawn. Six post-hoc methodological deviations are disclosed in `bangalore/results/research_audit_r1/protocol_readiness.md`.

## E5. Corrected research rounds v2 to v2t (October–November 2026)

| Round | What it did | Outcome |
|---|---|---|
| v2, v2b, v2c (Gates A–C) | Cleaned observed targets, persistence gate, leave-one-station-out (LOSO); residual formulation and imputation flag repaired | Station Gate C ties with ordinary kriging on 11 sites |
| v2g, v2h (W1–W8) | Architecture, λ sweep, sensor density, conformal, Group-DRO, SRTM terrain, citywide precheck | Weather found shifted by +5 h 30 min (time-zone mislabel); DEM null; Group-DRO lost to ridge (21.36 vs 20.59); conformal undercovered; citywide blocked |
| v2i | Weather timestamp measurement | Confirmed the time-zone mislabel |
| v2j | Corrected weather; 15-station, 60-arc graph; 18 channels; fixed benchmark, LOSO, λ and DEM checks | First corrected benchmark; no neural LOSO win; λ = 0.06 helps at 1 h but not at 24 h |
| v2k | Engineering closure: inventory of 2,141 artifacts, road-graph integrity, 35 architecture contrasts | Graph valid; ST-PIGNN beats Vanilla GCN, GRU-only and ST GRU-GCN at 3–12 h |
| v2l | Physics attribution from saved predictions | Effects mixed by horizon and seed; conservation unsupported |
| v2m | 50 MLP/TCN cells, 10 frozen comparisons | ST-PIGNN beats MLP at 6 and 12 h; no TCN contrast survives Holm |
| v2n | City scale: graph, features, Captum IG on MLP/TCN (228 records) | W6 ST-PIGNN loses to ridge in LOSO (22.31 vs 20.62) |
| v2o–v2q | Citywide extension; recovery of the canonical notebook | Compact spatial decoder defined |
| v2r | Station forecasts in 30 cross-fit folds; decoder; full-city run; RGDR | Decoder loses to IDW (27.36 vs 20.15) at 9/11 sites; 154,902 nodes in 1.1–1.3 s per step; RGDR stopped |
| Three pillars | Finite-volume conservation diagnostic, routing recovery, Captum IG on v2c/v2r checkpoints | Conservation validated only on synthetic domains; historical routing admitted 444 of 1,000 trips (+0.12% dose); IG ran on 9–18 examples ("mixed") |
| v2t | Routing closure: corrected capacity-feasible deferred acceptance, 1,428-node benchmark | All 252 requests admitted; dose vs shortest about −0.001% |

## E6. Controlled validation V3, V4 and V5 (November 2026)

* **V3, causal-timestamp rebuild.**
  * A future-mutation test showed that floored raw timestamps let a post-issue reading enter the issue hour.
  * 20 selection fits and 54 final fits were quarantined and never scored.
  * Amendment 02 froze a repaired array (`bd08d733…`), and 415 valid fits followed.
  * Findings: the GINEConv–GRU is competitive (10.90/13.67/15.49/15.38/14.30). The directional penalty is not a general improvement, and true wind does not beat shuffled wind.
* **V4, review closure.**
  * The historical centred-weather benchmark (8.03/12.34/14.71/15.51/13.90) used a c + 30 min weather record, so it is not forecast-origin safe.
  * 30 new 6 h fits showed that a stronger λ makes MAE worse (15.37 → 15.67 → 16.50).
  * A magnitude-matched Laplacian (15.23) and constant-north both beat true wind.
* **V5, targeted evidence.**
  * 160 new fits used 1.28 GPU-hours, and the selection was pushed (`b80aa59`) before scoring.
  * Topology was partially supported, the daily lag helped at every horizon, and the wind penalty was inconclusive.
  * There was no independent generalisation test. Part A gives the V5 numbers.

## E7. London replication (November–December 2026)

**Data gates (16–21 Nov).**
* L0 inventoried 85 PM2.5 codes; 35 had at least 17,520 observed hours.
* L0B matched all 916,633 API hours to official ratified/provisional flags.
* L0C proposed measurement tiers.
* L1-DATA acquired a 2016–2025 archive of 541 verified partitions and a Copernicus DSM.
* L1A, L1B and L1C covered network feasibility, a protocol candidate and operational feasibility. A strict operational primary was blocked because LAQN lacks first-publication times.
* D1–D3 covered weather engineering.

**ERA5 acquisition, D4 (21 Nov – 5 Dec).** CDS access was set up with a restartable watcher, a request ledger, recovery of expired jobs and a switch to annual requests. The result was 48/48 months for 2021–2024, then extended to October 2026. A one-command pipeline (`london/update.sh`) pulls new LAQN and ERA5 data and rebuilds the cleaned dataset.

**Protocol v1 (6 Dec).**
* 15 open decisions were closed from metadata and masks only.
* 21 stations; train 2021–22, validate 2023, test 2024; 220 GPU fits.
* The learning rate was chosen per horizon. The graph stage used original, self-loop and rewired graphs; the lag stage used lag24; six penalty families were each tested at three strengths.
* The selection was committed, then 2024 was scored once.
* Verdict: the Bengaluru model works at all five horizons (−0.18, −0.22, −0.23, −0.18, −0.10 vs ridge; 8%, 7%, 7%, 5%, 3%). Graph, daily lag and wind penalty were all inconclusive.

**Protocol v2 (6 Dec, post-test).**
* LightGBM (45 CPU fits) and attention with a self-only control (75 GPU fits) were added on the v1 data.
* On 2024, labelled post-test:
  * LightGBM beat v1 at 1, 3 and 6 h.
  * Attention beat v1 at 1 h (10%) and 3 h.
  * The self-only control was better than full attention at 12–24 h.
  * Attention weights were unrelated to distance (r = 0.05).

**Protocol v3 (6–7 Dec, clean).**
* All 71 LAQN PM2.5 sites since 2021 were screened. The 42-station network is the set of sites with at least 25% valid training hours, decided from masks only.
* 295 GPU fits and 45 LightGBM fits.
* The blend weights were chosen on 2024.
* The selection was pushed before any 2025 read, then 2025 was scored once (results in A4).

**Forecast-weather addition (7 Dec).**
* Archived IFS forecasts (latest run and previous day's run) replaced ERA5 for the frozen models on 2025, with a per-station offset calibrated on 2024.
* Losses were at most about 1%, and all conclusions held (commit `ba48fc0`).

**Explainability of the final models (7 Dec).** Integrated Gradients, TreeSHAP and permutation tests were run for the final London and Bengaluru models (A5).

**Terrain study (7 Dec).** The audit showed elevation was only a static station value. Bare-earth terrain was built for both cities and tested in every final model against shuffled-terrain controls. That took 275 fits: London ST-PIGNN 75, attention 50 and LightGBM 75, plus Bengaluru 75. A container restart and two background time limits interrupted the run, and every stage resumed from its checkpoints. A PyTorch 2.8 inference bug, NaN with per-sample attention masks, was found and worked around. Routing became slope-aware. Results are in A6.

## E8. Notebooks

| Notebook | What it shows |
|---|---|
| `london/notebooks/01_london_replication_training.ipynb` | Protocol v1: data, graph, causal batches, live training monitor, validation, selection, the 2024 verdict |
| `london/notebooks/02_london_stronger_candidates.ipynb` | Protocol v2: how LightGBM and attention work, their training, the post-test comparison |
| `london/notebooks/03_london_all_data.ipynb` | Protocol v3: the 71-site universe, network rule, arrays, training monitor, validation, selection, the 2025 test, the forecast-weather addition, explainability and terrain |
| `bangalore/notebooks/production/` | The original Phase-2 notebooks (`stpignn_v1`, `evaluated_wind_advection`), kept for history |

Each London notebook is generated by `build_0N.py` and executed with its outputs.

---

# Part F. Logs, results and reproduction

## F1. Logs and records

| Log | Where | What it holds |
|---|---|---|
| London resume | `london/logs/RESUME.md` | Newest-first state of every London phase, with exact commands |
| London experiment log | `london/logs/EXPERIMENT_LOG.md` | Timestamped record of every run and result, including when a test was touched |
| London decisions and actions | `london/logs/DECISIONS.md`, `ACTIONS.md` | Every protocol decision and who made it |
| London training logs | `london/logs/runs/*.log` | One JSON line per finished fit; rescoring and explainability runs |
| Bengaluru evidence ledger | `bangalore/docs/claude_paper.md` | Step-by-step record of the October rounds |
| Bengaluru agent run log | `bangalore/results/codex_log/` | Supervisor logs, decisions and resume notes of earlier runs |
| Frozen round records | `bangalore/final_blr_results/*/RESUME.md`, `logs/`, `verification/` | Each frozen round's state, logs and verification |
| Application change log | `bangalore/docs/CHANGELOG.md` | Application changes |

## F2. Results

| Folder | Contents |
|---|---|
| `london/results/protocol_v1/`, `protocol_v2/`, `protocol_v3/` | Selection files, baselines, analysis and comparison tables (`.md` and `.json`), networks, forecast-weather, explainability and terrain results |
| `london/docs/TERRAIN_STUDY.md`, `bangalore/final_blr_results/terrain_v6/`, `bangalore/results/terrain_routing_effect.md` | Terrain audit, terrain-variant training and results, slope-aware routing effect |
| `london/results/gate_*`, `l1a`, `l1c`, `d4_meteorology`, `pipeline` | Data-gate reports and the cleaning report |
| `bangalore/final_blr_results/controlled_validation_v5/` | Latest Bengaluru verdict, model register, tables T1–T8, figures F1–F4, checkpoints, predictions, verified ZIP |
| `.../controlled_validation_v4_review_closure/`, `controlled_validation_v3/` | Leakage lineage, wind controls, causal array, 415 fits |
| `.../final_research_v2r/`, `final_routing_closure/v2t/`, `final_three_pillars/` | Citywide, routing and earlier Captum work |
| `.../ST_PIGNN_COMPLETE_RESEARCH_MONOGRAPH/` | A 16-volume record of the Bengaluru research history |
| `.../ieee_paper_evidence/`, `ieee_publication_assets*/` | Evidence handoff, reviewer matrices, LaTeX tables and figures |
| `bangalore/results/explainability_v5_final/` | Explainability of the final Bengaluru model |

## F3. Code catalogue

**London (`london/`):**
* `pipeline/` (`laqn.py`, `era5.py`, `clean.py`, `run.py`, `config.json`): the update and cleaning pipeline.
* `scripts/`: the data gates, historical archive tools and ERA5 acquisition (`d4_*`).
* `model/`:
  * `build_arrays.py` and `select_network_v3.py`: data arrays and the network rule.
  * `context.py`: data, graph, causal batches and the test lock.
  * `train.py`: ST-PIGNN stages.
  * `attention.py` and `train_v2.py`: the attention model.
  * `lgbm.py`: LightGBM.
  * `baselines.py`, `write_selection.py`, `score_test.py`, `analyze.py` and `compare_v2.py`: baselines, selection, scoring and statistics.
  * `forecast_weather.py` and `weather_sensitivity.py`: the forecast-weather test.
  * `explain_core.py` and `explain_v3.py`: explainability.
  * `monitor*.py` and `run_v3.sh`: monitoring and the restart-safe chain.
* `tests/`: data integrity, ERA5, pipeline and protocol tests.

**Bengaluru (`bangalore/`):**
* `scripts/` holds about 98 research scripts grouped by round: data pulls, graph building, audits, training gates, evaluation, scalers, reporting, supervisors and `explain_v5_final.py`.
* The frozen rounds keep their own scripts in `final_blr_results/<round>/scripts/`.

## F4. Reproducing the main results

* **Bengaluru V5:** follow `bangalore/final_blr_results/controlled_validation_v5/REPRODUCIBILITY.md`. Scores can be recomputed from saved predictions, and `verification/` re-checks them.
* **London v3:** run `london/model/run_v3.sh` (restart-safe), with `LONDON_PROTOCOL=v3` for every script.
  * Forecast-weather rescore: set `LONDON_WEATHER=ifs_stitched` or `ifs_day1` and run the test scripts, then `model/weather_sensitivity.py`.
  * Explainability: `LONDON_PROTOCOL=v3 python london/model/explain_v3.py` from the repo root, and `PYTHONPATH=. python scripts/explain_v5_final.py` from `bangalore/`.
* **Application:** `cd bangalore && docker compose up`, with a `.env` made from `.env.example`.

---

# Part G. Deliverables and open items

**Deliverables:**
* The Phase-1 internal synopsis report.
* The earlier Phase-2 report, which used the withdrawn numbers.
* The corrected Phase-2 report (December 2026), rebuilt from the frozen record, with the team's frontend sections, the London replication and explainability.
* IEEE evidence packages and reviewer matrices for the BigData and DELCON submissions.
* The 16-volume research monograph.
* This record.

**Open items:**
* Connect the corrected station model to the live API and re-measure latency on Python 3.11.
* Run an untouched Bengaluru test period once new data accumulates.
* Collect roadside measurements to validate road-level estimates and exposure.
* Add LightGBM and attention models to the Bengaluru comparison. Adopt scaled ST-PIGNN edges for London's 1–3 h forecasts.
* Replace London's ground-filtered DSM with the Environment Agency 1 m LiDAR DTM. Add boundary-layer height (stability) as a weather input.
* Optional: a 2026 London check on provisional data, labelled provisional.
* Merge the London branch into main through a pull request.
