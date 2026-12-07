# Capstone: Complete Project Record

**Project:** A Cross-Scale Geospatial Logic for Real-Time Urban Toxicity Orchestration to Aid Healthy Navigation for Vulnerable Commuters

**Team 17, Dept. of Computer Science and Business Systems, NMIT Bengaluru:** Mounanjali L (1NT23CB033), Punati Hitesh (1NT23CB041), Tejas V K (1NT23CB058), Tharun P (1NT23CB059). Guide: Dr Vasanthakumar G U.

**Repository:** https://github.com/svmtejas84/Capstone. Record compiled 7 December 2026 from the repository contents, the frozen research record and the project logs.

This document covers the whole project in one place. Part A gives the final model, results and findings. Part B covers the project, its structure and its system. Part C tells the full history from the first prototype to the London replication. Part D is a reference catalogue of scripts, logs, results and how to reproduce them.

---

# Part A. Final model, results and findings

## A1. The final model in one paragraph

The final forecaster is the **ST-PIGNN**: a small graph neural network that forecasts hourly PM2.5 at air-quality monitoring stations 1, 3, 6, 12 and 24 hours ahead. Two GINEConv layers pass messages between neighbouring stations, using the distance between them as an edge feature. A GRU then reads the last 12 hours, and a residual head predicts how PM2.5 will change from the latest genuine observation. The best version adds a **daily-lag input**: the reading 24 hours before the target hour, if it was really observed before the forecast was issued. An optional training-only **wind-direction penalty** discourages predictions that rise downwind. Every input obeys a strict **issue-time rule**, so nothing measured after the forecast is issued can leak in.

## A2. Architecture

| Component | Final setting |
|---|---|
| Graph | 15 Bengaluru stations, each linked to its 4 nearest neighbours: 60 directed arcs with UTM length (m) as the edge attribute |
| Inputs per station-hour | 18 channels: 13 environmental (pollutants, weather), 1 observed/imputed flag for delayed PM2.5, 4 cyclic calendar. The best model adds 3 daily-lag channels (value, availability, age) on the last row |
| Spatial encoder | 2 × GINEConv (edge-aware message passing) |
| Temporal encoder | 1 × GRU over a 12-hour window, hidden width 64, dropout 0.1 |
| Output | Residual over the last observed PM2.5 (the anchor) in normalised log1p space, converted back to µg/m³ |
| Parameters | 43,393 (43,585 with daily lag) |
| Loss | Masked MSE on observed targets + λ·R_D (wind penalty, optional, ramped over 5 epochs) |
| Training | AdamW, batch 512, weight decay 0.01, clip 0.3, ≤30 epochs, patience 5, best validation MAE from epoch 10, 5 fixed seeds; the reported model is the mean of the 5 seeds' predictions |
| Issue-time rule | Forecast for target T at horizon h is issued at c = T − h; feature rows c − 11 … c; pollutant values in row c come from c − 1 or earlier; weather is the archive record stamped c − 30 min |

The wind penalty applies to arcs i → j within ±37.5° of the downwind direction:

```
R_D = Σ m_ij · [ max(0, (ŷ_j − ŷ_i) / s_p · sigmoid(d_ij / 1000)) ]²  /  max(1, Σ m_ij)
```

It is a concentration-ordering heuristic. It is not a Gaussian plume model and it does not enforce mass conservation.

## A3. Bengaluru results (frozen V5 record)

All methods are scored on the same 14,583 observed station-hours per horizon in the test period, 23 September 2025 to 28 March 2026 (11 stations with labels). Neural rows are five-seed ensembles.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| Station training mean | 20.96 | 20.96 | 20.96 | 20.96 | 20.96 |
| Climatology (hour × weekday) | 21.47 | 21.47 | 21.47 | 21.47 | 21.47 |
| Persistence | 11.39 | 14.57 | 17.30 | 19.16 | 14.97 |
| Same-hour-yesterday | 14.13 | 14.13 | 14.13 | **14.13** | 14.97 |
| Weather ridge | 11.74 | 14.54 | 16.60 | 17.42 | 15.39 |
| MLP | 11.00 | 13.66 | 15.79 | 16.10 | 14.38 |
| TCN | 10.93 | 13.65 | 15.80 | 15.64 | 14.44 |
| GRU only | 11.15 | 13.71 | 15.73 | 16.16 | 14.76 |
| Vanilla GCN | 11.53 | 14.63 | 17.53 | 19.42 | 14.92 |
| ST GRU-GCN | 11.53 | 14.65 | 17.42 | 19.33 | 15.00 |
| Adaptive-graph ST | 10.97 | 14.50 | 16.01 | 17.18 | 14.33 |
| ST-PIGNN (12 h window, no penalty) | 10.90 | 13.67 | 15.49 | 15.38 | 14.30 |
| **ST-PIGNN + daily lag (final)** | **10.58** | **12.81** | **14.11** | 14.94 | **13.92** |

MAE in µg/m³; lower is better. R² of the final model: 0.41, 0.27, 0.20, 0.17, 0.34.

**Topology control** (12-hour model, MAE):

| Graph | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| Original 60-arc graph | 10.90 | 13.67 | 15.49 | 15.38 | 14.30 |
| Self-loops only | 10.91 | 13.78 | 15.69 | 16.27 | 14.67 |
| Degree-preserving rewired | 10.92 | 13.66 | 15.48 | 15.39 | 14.27 |

**Wind-penalty fairness grid** (6 h, each family's λ chosen on validation): actual wind 15.37, no penalty 15.49, within-month shuffle 16.63, full shuffle 16.51, reversed 16.32, constant north 15.69, Laplacian 16.33.

![Daily-lag information: MAE by horizon and paired improvement with 7-day block 95% CIs](bangalore/final_blr_results/controlled_validation_v5/figures/F2_lag_information.png)

![Graph topology controls across horizons](bangalore/final_blr_results/controlled_validation_v5/figures/F1_graph_topology.png)

![Six-hour validation-selected wind-penalty comparison](bangalore/final_blr_results/controlled_validation_v5/figures/F3_regularizer_grid.png)

## A4. London results (independent replication, protocol v3)

London's LAQN network, 42 model stations, ERA5 weather. Trained on 2021–2023, all choices made on 2024, and a clean 2025 test scored once after the selection file was pushed. 13 stations, 107,571 paired station-hours per horizon.

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| Persistence | 2.64 | 3.37 | 4.08 | 4.78 | 5.28 |
| Same-hour-yesterday | 5.20 | 5.20 | 5.20 | 5.20 | 5.28 |
| Ridge | 3.17 | 3.45 | 3.99 | 4.36 | 4.56 |
| ST-PIGNN (Bengaluru model) | 2.34 | 2.94 | 3.49 | 3.98 | 4.50 |
| ST-PIGNN + daily lag | 2.33 | 2.91 | 3.45 | 3.98 | 4.47 |
| LightGBM | 2.23 | 2.80 | 3.34 | 3.88 | 4.35 |
| Attention across stations | 2.14 | 2.86 | 3.43 | 3.92 | 4.45 |
| **Blend: LightGBM + attention** | **2.14** | **2.79** | **3.32** | **3.85** | **4.35** |

With archived ECMWF IFS forecast weather instead of ERA5, the blend scores 2.142/2.803/3.351/3.876/4.351 (latest run) and 2.146/2.805/3.349/3.871/4.348 (previous day's run). Each model loses at most about 1.3% MAE, and every conclusion holds.

## A5. Findings

1. **The forecaster works on clean data.** In London's untouched 2025 test, the Bengaluru model beats ridge by 0.83, 0.51, 0.50 and 0.38 µg/m³ at 1–12 h (Holm p = 0.0005), and beats persistence at every horizon. At 24 h it ties with ridge.
2. **In Bengaluru the daily-lag ST-PIGNN is the best model at 1, 3 and 24 h.** It ties same-hour-yesterday at 6 h and loses to it at 12 h (by 0.81 µg/m³).
3. **The daily-lag input is the most useful addition in Bengaluru.** It improves every horizon by 0.31–1.39 µg/m³, with all five seeds agreeing. In London the gain is small (0.03–0.04 µg/m³ at 3, 6 and 24 h).
4. **The graph helps only a little, and its geography does not matter.** In Bengaluru the real graph beats self-loops (most at 12 h, −0.89), but a randomly rewired graph does as well. In London the graph adds nothing.
5. **The wind-direction penalty is not shown to help.** In Bengaluru its 6 h gain over no penalty is −0.13 (CI −0.42 to +0.10). In London it is −0.017 (Holm p = 0.06). Fake-wind controls are not reliably worse.
6. **Stronger models exist.** In London a LightGBM + attention blend beats the Bengaluru model at every horizon by 3–9% (Holm p = 0.0005).
7. **Road-level maps and routing are demonstrations, not validated results.** Station-isolated tests lost to simple interpolation (decoder MAE 27.36 against 20.15 for IDW). The corrected matcher works, but its modelled dose change against the shortest route is about −0.001%.
8. **Earlier headline numbers are withdrawn.** The global MAE of 53.14 µg/m³ and the 1.404% physical violation rate came from a pipeline with target-hour leakage and are not comparable.

## A6. Limits on these results

- The Bengaluru test period had been examined in earlier rounds, so the Bengaluru numbers are exploratory. London 2025 is the only clean test.
- Bengaluru labels are sparse: 7.1% of training station-hours are observed, and 84.9% of 6-hour training input slots are imputed.
- Weather and station release delays were not measured, so timestamp causality is not proof of operational availability.
- No roadside measurements exist to validate street-level concentrations or exposure.

---

# Part B. The project and its system

## B1. Goal

Air pollution falls hardest on people who walk, cycle or ride open vehicles, because they breathe faster. The inhaled dose is Dose = C × RMV × t (concentration × respiratory minute volume × time). Ordinary navigation ignores this dose. The project set out to forecast PM2.5, estimate it across Bengaluru's 154,902-node road network, convert it to mode-specific dose, and route commuters through cleaner corridors without overloading any one of them.

## B2. Repository structure

```
Capstone/
|-- README.md                     two-city overview
|-- PROJECT_COMPLETE_RECORD.md    this document
|-- bangalore/                    Bengaluru research and the routing application
|   |-- FOLDER_GUIDE.md           map of the folder (start here)
|   |-- ingestion/                live data pulls, Redis publishing, data fusion
|   |-- gnn/                      application model, inference, explainability, physics helpers
|   |-- router/                   FastAPI app (api/), edge cost, audit, rust_astar/ crate
|   |-- matcher/                  Gale-Shapley, edge-capacity allocator, capacity models
|   |-- shared/                   config, Redis client, schemas, physics constants
|   |-- src/stpignn/              corrected research models, data and evaluation code
|   |-- scripts/                  ~97 research pipeline scripts, by round (_v2 ... _v2t)
|   |-- app/frontend/             React 18 + Vite + h3-js map client
|   |-- data/                     raw/, processed/, graphs/, dem/, cache/ (2.2 GB, mostly untracked)
|   |-- results/                  working results of rounds v2 to v2j (359 MB)
|   |-- final_blr_results/        frozen, hashed research record (1.6 GB, read-only)
|   |-- notebooks/                production/, drafts/, results/
|   |-- docs/                     architecture, physics, model card, testing, evaluation notes
|   |-- tests/                    research-code tests
|   |-- docker-compose.yml, pyproject.toml
|-- london/                       independent London replication
    |-- README.md, PROJECT_SCOPE.md
    |-- pipeline/                 one-command LAQN + ERA5 update and cleaning
    |-- scripts/                  data gates L0-L1C, D1-D3, D4 ERA5 acquisition
    |-- model/                    arrays, training, LightGBM, attention, scoring, analysis
    |-- notebooks/                01 v1 training, 02 stronger candidates, 03 all data (v3)
    |-- docs/                     protocols v1-v3, registries, decisions
    |-- logs/                     RESUME, EXPERIMENT_LOG, DECISIONS, ACTIONS, runs/
    |-- results/                  gate reports, protocol_v1/v2/v3 tables
    |-- tests/                    data, ERA5 and protocol tests
```

The repository was reorganised on 5 December 2026: the former root moved into `bangalore/` using `git mv`, so paths inside it are unchanged. Run Bengaluru code from `bangalore/` and London code from the repository root.

## B3. Data

**Bengaluru.** Station pollutants come from CPCB regulatory monitors through the OpenAQ v3 API; 23 stations were mapped and 15 carry the forecasting time series. Weather comes from the Open-Meteo ERA5 archive, background air quality from CAMS, and roads from OpenStreetMap via OSMnx. The 2023 OpenAQ record is empty for every station, and this gap is documented, not hidden. The causal array has 37,152 hourly rows. Splits: train 2022-01-01 to 2025-06-29, validation 2025-07-01 to 2025-09-21, test 2025-09-23 to 2026-03-28. Mean PM2.5 rises from 25.0 µg/m³ in validation to 44.4 in test.

**Road graph.** 154,902 nodes and 393,089 raw directed OSM edges, which become 424,550 message-passing arcs after removing self-loops, adding reverse arcs and deduplicating. The graph is one connected component, and every node has SRTM elevation.

**London.** LAQN ratified hourly PM2.5, PM10 and NO2, 2021–2025 (a 2016–2025 archive of 541 verified partitions was acquired first). ERA5 single-level reanalysis comes from the Copernicus CDS (48/48 months for 2021–2024, then 2025), with per-site u10, v10, temperature, humidity, pressure and precipitation. The v3 arrays are 43,824 hours × 42 stations × 16 channels.

## B4. The application system

| Layer | Implementation |
|---|---|
| Ingestion | `ingestion/ingestor.py` pulls Open-Meteo and AQICN every 15 minutes and publishes to Redis streams `weather:live`, `airquality:live`, `sensors:live`; a second loop refreshes graph toxicity every 5 minutes |
| Fusion | `ingestion/data_fusion.py`: inverse-distance weighting from sensors to edge midpoints, with a wind factor |
| Inference | `gnn/stpignn_inference.py` predicts edge PM2.5 for route subgraphs using the legacy checkpoint `citywide_stpignn_best.pt`, with persistence as fallback |
| Dose | `router/edge_cost.py` with RMV from `shared/physics_config.py`: walking 1.2, cycling 3.5 m³/h |
| Routing | `router/api/routes.py` runs NetworkX A* on a dose-weighted graph and returns up to 3 candidates; a standalone Rust A* crate is in `router/rust_astar/` |
| Allocation | `matcher/gale_shapley.py` (route-level batch matching) and `matcher/edge_capacity_da.py` (deferred acceptance with directed-edge quotas) |
| Audit | `router/stake_audit.py` hashes each recommended route into a Redis audit log, readable at `GET /audit/{stake_hash}` |
| API | FastAPI: `POST /route`, `GET /plume`, `GET /health`, `GET /audit/{stake_hash}` |
| Front end | React 18, Vite 5, h3-js hexagon maps (`app/frontend`) |
| Deployment | `docker-compose.yml`: redis (6379), api (8000), ingestion, frontend (5173); training runs on the V100 host |

**Known gaps:** the live API still serves the pre-audit road-graph checkpoint, not the corrected station model, and the Rust crate is not called by the API. On the server's Python 3.9, 79 of 81 tests pass. The 2 failures are /route tests, because the project needs Python 3.11 (`zip(strict=)`).

## B5. Hardware and tools

NVIDIA Tesla V100-PCIE 32 GB on a shared JupyterHub server; PyTorch 2.8 (CUDA 12.8), PyTorch Geometric 2.6.1, LightGBM, Captum, OSMnx, NetworkX, pandas/Parquet, FastAPI, Redis 7, React/Vite, Docker Compose, pytest, ruff.

---

# Part C. Full history

## C1. Timeline

| Period | Commits | What happened |
|---|---|---|
| Semester VI (to Feb 2026) | — | Phase-1 proof of concept: live environmental component, PI-GNN on sub-graphs, Gale-Shapley matcher, Rust A*; internal synopsis report |
| March 2026 | 23 | Data automation pipeline, physics configuration (Pasquill classes, EPA RMV), first ST-PIGNN, documentation |
| April 2026 | 18 | Training runs on the V100, notebooks, two-wheeler mode |
| May 2026 | 12 | Scaler evaluation, persistence leakage fix, routing fixes, Python 3.9 compatibility |
| June 2026 | 4 | Explainability, 64-cluster evaluation, macro metrics (the later-withdrawn MAE 53.14) |
| August 2026 | 1 | Capacity-aware toxicity routing |
| October 2026 | 56 | Audit of the canonical notebook; cleaned targets; rounds v2–v2j (gates, W-series, timestamp fixes) |
| November 2026 | 158 | v2k–v2t closure rounds; controlled validation V3, V4, V5; London data gates and ERA5 acquisition |
| December 2026 | 32 (to 7 Dec) | Repository reorganisation; Phase-2 report; London protocols v1, v2, v3 and the forecast-weather test |

The repository has 304 commits on the current branch as of 7 December 2026.

## C2. Phase-1 proof of concept

The Phase-1 system had four parts. A Live Environmental Component fused Sentinel-5P/CAMS, ERA5 wind and OpenAQ station data. A PI-GNN described as a Gaussian plume model with urban-canyon corrections predicted road toxicity. A Gale-Shapley matcher spread commuters across green corridors, and a Rust/WASM A* router used mode-specific inhalation rates. It ran on cached data and small sub-graphs (for example the Hebbal flyover).

## C3. The original Phase-2 pipeline (March–June 2026)

The first full-city model, in `notebooks/production/stpignn_v1.ipynb` and `evaluated_wind_advection.ipynb`, was a 16-channel GINE–GRU over 64 K-Means road partitions. It used a directional hinge loss and FP16 mixed precision on the V100. It reported a global MAE of 53.14 µg/m³, RMSE 89.11 and a "physical violation rate" of 1.404%, with Integrated Gradients feature rankings. The earlier Phase-2 report used these numbers.

## C4. The audit (October 2026)

A line-by-line audit of the canonical notebook (branch `audit/canonical-notebook-20261023`) found these problems:

- pollutant values from the target hour entered the inputs;
- station histories were copied across road nodes, so most "road" targets were not real observations;
- the timeline could wrap around;
- 7,134 cross-partition arcs were dropped by the 64-way partitioning;
- the "elevation" channel was a synthetic proxy of the UTM northing;
- the "physics" term was an endpoint hinge with no time derivative, flux, emissions or mass balance;
- the legacy benchmark compared against an untrained baseline.

The headline numbers were therefore withdrawn. Six post-hoc methodological deviations from these rounds are disclosed in `results/research_audit_r1/protocol_readiness.md`.

## C5. Corrected research rounds v2 to v2t (October–November 2026)

| Round | What it did | Outcome |
|---|---|---|
| v2, v2b, v2c (Gates A–C) | Cleaned observed targets, persistence gate, LOSO; residual formulation and lag-imputation flag repaired | Station Gate C tie with ordinary kriging on 11 sites |
| v2g, v2h (W1–W8) | Architecture, λ sweep (W7), sensor density (W4), conformal intervals, Group-DRO, SRTM terrain (W3), citywide precheck (W8) | Weather found shifted by +5 h 30 min; DEM null; Group-DRO lost to ridge (21.36 vs 20.59); conformal undercovered; citywide blocked |
| v2i | Weather timestamp measurement | Confirmed the time-zone mislabel |
| v2j | Corrected weather; 15-station, 60-arc graph; 18 channels; fixed benchmark, LOSO, λ check, DEM control | First corrected benchmark; no neural LOSO win; λ = 0.06 helps at 1 h but not at 24 h |
| v2k | Engineering closure: inventory of 2,141 artifacts, road-graph integrity, 35 architecture contrasts | Graph structurally valid; ST-PIGNN beats Vanilla GCN, GRU-only and ST GRU-GCN at 3–12 h; full-road inference blocked |
| v2l | Physics attribution from saved predictions | Effects mixed by horizon and seed; conservation and specificity unsupported |
| v2m | 50 MLP/TCN cells, 10 frozen comparisons | ST-PIGNN beats MLP at 6 and 12 h; no TCN contrast survives Holm |
| v2n | City scale: graph, features, Captum IG (228 records) | W6 ST-PIGNN loses to ridge in LOSO (22.31 vs 20.62); direct full-city inference blocked |
| v2o–v2q | Citywide extension and recovery of the canonical notebook | Compact spatial decoder (1,249 parameters) defined |
| v2r | Station forecasts in 30 cross-fit folds; decoder; full-city run; RGDR | Decoder loses to IDW (27.36 vs 20.15) at 9/11 sites; 154,902 nodes estimated in 1.1–1.3 s per time step; RGDR stopped at feasibility (2.48% edge mass retained) |
| Three pillars | Finite-volume conservation diagnostic, routing recovery, Captum | Conservation formulation validated only on synthetic domains; historical routing run admitted 444 of 1,000 trips with +0.12% dose |
| v2t | Routing closure: corrected capacity-feasible deferred acceptance, 1,428-node benchmark | All 252 requests admitted; dose change against shortest about −0.001% |

## C6. Controlled validation V3, V4 and V5 (November 2026)

**V3, causal-timestamp rebuild.** A future-mutation test showed that floored raw timestamps let a post-issue reading enter the issue hour. Twenty selection fits and 54 final fits were quarantined and never scored. Amendment 02 froze a repaired array (SHA-256 `bd08d733…`) that delays pollutant rows and the anchor strictly before issue. 415 valid fits followed. Findings: the GINEConv–GRU is competitive (10.90/13.67/15.49/15.38/14.30). Directional regularisation is not a general improvement (worse at 1 h and 24 h). True wind does not beat shuffled wind.

**V4, review closure.** Showed that the historical centred-weather benchmark (8.03/12.34/14.71/15.51/13.90) used a c + 30 min record and is not forecast-origin safe. 30 new 6-hour sensitivity fits: stronger λ makes MAE worse (15.37 → 15.67 → 16.50). A magnitude-matched Laplacian does better than true wind (15.23). Constant-north beats true wind.

**V5, targeted evidence.** 160 new fits, 1.28 GPU-hours, with selection pushed (`b80aa59`) before scoring. Topology was partially supported, the daily lag helped at every horizon, and the wind penalty was inconclusive. There was no independent generalisation test. Part A gives the V5 numbers.

## C7. London replication (November–December 2026)

**Data gates (16–21 Nov).** L0 inventoried 85 PM2.5 codes, and 35 had at least 17,520 observed hours. L0B matched all 916,633 API hours to official ratified/provisional flags. L0C proposed measurement tiers (A 0, B 27, C 8). L1-DATA acquired a 2016–2025 archive of 541 verified partitions and a Copernicus DSM. L1A, L1B and L1C covered network feasibility, a protocol candidate, and operational feasibility (strict operational primary blocked, because LAQN lacks first-publication times). D1–D3 covered weather engineering.

**ERA5 acquisition, D4 (21 Nov – 5 Dec).** CDS access was set up with a restartable watcher, a request ledger, recovery of expired jobs and a switch to annual requests. It finished with 48/48 months for 2021–2024. A one-command update pipeline (`london/update.sh`) now pulls new LAQN and ERA5 data and rebuilds the cleaned dataset.

**Protocol v1 (6 Dec).** 21 stations; train 2021–22, validate 2023, test 2024 scored once; 220 fits. The Bengaluru model beat ridge at every horizon (−0.10 to −0.23 µg/m³, Holm p = 0.0005). Graph, daily lag and wind penalty were all inconclusive.

**Protocol v2 (6 Dec, post-test).** Added LightGBM (45 CPU fits) and a cross-station attention model (75 GPU fits). On 2024, labelled post-test, attention was 10% better at 1 h and LightGBM 2–5% better at 1–6 h. The attention weights were unrelated to distance (r = 0.05).

**Protocol v3 (6–7 Dec, clean).** All 71 LAQN PM2.5 sites since 2021 were screened, giving a 42-station network. The run had 295 GPU fits and 45 LightGBM fits. The selection was committed and pushed (`e8921b9`) before any 2025 value was read, and 2025 was scored once. Results are in A4. A later addition re-scored the frozen models with archived ECMWF IFS forecasts (commit `ba48fc0`).

## C8. Reports and deliverables

- Phase-1 internal synopsis report (Semester VI).
- Earlier Phase-2 report (Team 17), which used the withdrawn pipeline numbers.
- Corrected Phase-2 report (December 2026), with sections 1–8 rebuilt from the frozen record, frontend sections written by the team, and London section 8.5.
- IEEE evidence packages (`ieee_paper_evidence/`, `ieee_publication_assets_v2v/v2w`), reviewer matrices for the rejected BigData and DELCON submissions, and a 16-volume research monograph.

---

# Part D. Reference catalogue

## D1. Bengaluru scripts (`bangalore/scripts/`)

| Group | Scripts |
|---|---|
| Data pulls | `pull_airquality`, `pull_weather`, `pull_stations`, `pull_stations_missing_targeted`, `pull_stations_2023_remap_retry` |
| Building data and graphs | `build_data_v2`, `build_data_v2j`, `build_graph_tensors`, `build_gapfill_derived_layer`, `finalize_data_layer`, `finalize_gnn_assets`, `sync_on_entry` |
| Audits and checks | `audit_canonical`, `audit_old_cleaning`, `audit_r1_recompute`, `check_canonical_refactor_parity`, `check_full_replay_parity`, `check_processed_time_format`, `check_station_year_coverage`, `diagnose_data_v2`, `diagnose_v2c`, `diagnose_scalers`, `input_diagnosis_v2g2`, `input_fix_v2g` |
| Training and gates | `train_gate_v2`, `lambda_sweep_v2g`, `lambda_check_v2j`, `physics_controls_v2c`, `stpignn_ablation_dem`, `dem_study_v2g/v2h/v2j`, `lowdata_v2g/v2h`, `loso_groupdro_v2h`, `conformal_v2h` |
| Evaluation | `benchmark_v2g`, `benchmark_v2j`, `evaluate_baselines_v2`, `evaluate_loso_v2/v2c/v2g/v2j`, `evaluate_station_lso`, `evaluate_stpignn_holdout`, `evaluate_pvr_gate_v2`, `evaluate_legacy_checkpoint_v2`, `evaluate_routing_gs`, `protocol_inflation_v2h`, `weather_fix_comparison_v2j` |
| Scalers | `fit_scalers`, `extract_scaler`, `compute_and_store_global_scaler`, `store_scalers_redis`, `evaluate_with_scalers`, `evaluate_holdout_with_scalers`, `generate_calibration_pairs*`, `generate_holdout_pairs` |
| Reporting | `summarize_*`, `append_*`, `per_zone_report`, `plot_kmeans64_cluster_map`, `write_additional_eval_report` |
| Supervisors | `run_supervised.sh`, `run_*_supervised*.sh`, `run_benchmark_v2j`, `run_loso_v2j`, `run_lambda_check_v2j`, `run_dem_v2j` (locking, per-attempt logs, bounded restarts) |
| Notebook tooling | `replay_canonical`, `rewire_canonical_notebook`, `rewire_notebook_explain` |
| Demos | `demos/hpc_demo.py`, `demos/demo_test_run.py`, `quickstart` |

The frozen rounds keep their own scripts inside `final_blr_results/<round>/scripts/`, for example `controlled_validation_v3/scripts/build_causal_array.py` and `controlled_validation_v5/scripts/train_graph_lag.py`, `analyze_v5.py`.

## D2. London code

| Folder | Contents |
|---|---|
| `pipeline/` | `laqn.py`, `era5.py`, `clean.py`, `run.py`, `config.json`: the update and cleaning pipeline |
| `scripts/` | `l0_*`, `l0b_*`, `l0c_*`, `l1a_*`, `l1c_*` data gates; `historical_*` archive tools; `d1d3_*` weather engineering; `d4_*` CDS ERA5 plan, submit, watch, recover, process and validate; `dryrun_graph_tensor.py` |
| `model/` | `build_arrays.py`, `select_network_v3.py`, `train.py`, `train_v2.py`, `attention.py`, `lgbm.py`, `baselines.py`, `write_selection.py`, `score_test.py`, `analyze.py`, `compare_v2.py`, `forecast_weather.py`, `weather_sensitivity.py`, `monitor*.py`, `run_v3.sh` |
| `notebooks/` | `01_london_replication_training`, `02_london_stronger_candidates`, `03_london_all_data` (each generated by its `build_0N.py`) |
| `tests/` | data integrity, ERA5 maths and ledger, pipeline and protocol tests |

## D3. Logs and records

| Log | Where | What it holds |
|---|---|---|
| Evidence ledger | `bangalore/docs/claude_paper.md` | Step-by-step record of the October rounds (4b–4j) |
| Codex run log | `bangalore/results/codex_log/RESUME.md`, `runs/` | Supervisor logs of earlier agent runs |
| Round records | `final_blr_results/*/RESUME.md`, `logs/`, `verification/` | Each frozen round's run state, logs and verification |
| London resume | `london/logs/RESUME.md` | Newest-first state of every London phase, with exact commands |
| London experiment log | `london/logs/EXPERIMENT_LOG.md` | Timestamped record of every run and result |
| London decisions | `london/logs/DECISIONS.md`, `ACTIONS.md` | Supervisor decisions and actions |
| Training logs | `london/logs/runs/*.log` | One JSON line per finished fit |
| Change log | `bangalore/docs/CHANGELOG.md` | Application changes |

## D4. Frozen results (`bangalore/final_blr_results/`)

| Folder | Contents |
|---|---|
| `controlled_validation_v5/` | Latest verdict, model register, tables T1–T8, figures F1–F4, checkpoints, predictions, verified ZIP |
| `controlled_validation_v4_review_closure/` | Leakage lineage, wind controls, penalty audits |
| `controlled_validation_v3/` | Causal array, 415 fits, baselines, 20-contrast register |
| `final_research_v2r/` | Citywide forecasts, decoder, road predictions, RGDR |
| `final_routing_closure/v2t/` | Corrected matcher benchmark and claim decision |
| `final_three_pillars/` | Physics diagnostic, routing recovery, Captum |
| `city_scale/`, `citywide_extension/` | v2n–v2q studies |
| `ST_PIGNN_COMPLETE_RESEARCH_MONOGRAPH/` | 16 volumes covering the whole research history |
| `ieee_paper_evidence/`, `ieee_publication_assets*/` | Evidence handoff, reviewer matrices, LaTeX tables and figures |
| `second_city_handover/` | Handover pack used to start London |

## D5. Reproducing the main results

- **Bengaluru V5:** follow `final_blr_results/controlled_validation_v5/REPRODUCIBILITY.md`. Scores can be recomputed from the saved predictions, and `verification/` re-checks them.
- **London v3:** `london/model/run_v3.sh` (restart-safe). Use `LONDON_PROTOCOL=v3` for every script, and `LONDON_WEATHER=ifs_stitched|ifs_day1` for the forecast-weather re-score.
- **Application:** `cd bangalore && docker compose up` with a `.env` from `.env.example`.

## D6. Open items

- Connect the corrected station model to the live API and re-measure latency on Python 3.11.
- Run an untouched Bengaluru test period once new data accumulates.
- Collect roadside measurements to validate road-level estimates and exposure.
- Add LightGBM and attention models to the Bengaluru comparison.
- Merge the London branch and push the forecast-weather commit.
- Set up an independent durable backup of the full experiment archive.
