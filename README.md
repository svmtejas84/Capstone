# Capstone: toxicity-aware navigation for Bengaluru

**A Cross-Scale Geospatial Logic for Real-Time Urban Toxicity Orchestration to Aid Healthy Navigation for Vulnerable Commuters**

Team 17, Dept. of Computer Science and Business Systems, NMIT Bengaluru: Mounanjali L, Punati Hitesh, Tejas V K, Tharun P. Guide: Dr Vasanthakumar G U.

The project forecasts hourly PM2.5 at air-quality monitoring stations 1 to 24 hours ahead with a physics-informed spatio-temporal graph neural network (ST-PIGNN). It then uses the air field to suggest routes that cut the dose a walker, cyclist or rider inhales. The model was built on Bengaluru and replicated independently on London, using strict leakage-free methods throughout.

[![CI](https://github.com/svmtejas84/Capstone/actions/workflows/ci.yml/badge.svg)](https://github.com/svmtejas84/Capstone/actions/workflows/ci.yml)

## Where to start

| You want to | Open |
|---|---|
| Understand the whole project and its results | [`CAPSTONE_PROJECT_RECORD.md`](CAPSTONE_PROJECT_RECORD.md) (also `.docx`). Part A covers the final models and findings. |
| Read the submitted report | `reports/Major_Project_Phase_2_Report_Updated.docx` |
| Run the web app | `./start.sh` (Windows: `start.cmd`) from this folder. See [`bangalore/app/README.md`](bangalore/app/README.md). |
| Work on the Bengaluru research | [`bangalore/FOLDER_GUIDE.md`](bangalore/FOLDER_GUIDE.md) |
| Work on the London replication | [`london/README.md`](london/README.md) and [`london/logs/RESUME.md`](london/logs/RESUME.md) |
| Read about terrain and slope-aware routing | [`london/docs/TERRAIN_STUDY.md`](london/docs/TERRAIN_STUDY.md) |

## Results at a glance

PM2.5 mean absolute error (MAE) in µg/m³; lower is better.

| | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| Bengaluru, final ST-PIGNN + daily lag (15 stations, exploratory test) | 10.58 | 12.81 | 14.11 | 14.94 | 13.92 |
| London, LightGBM + attention blend (42 stations, 2025 scored once) | 2.136 | 2.794 | 3.322 | 3.848 | 4.354 |
| London 2026 (scored once): ST-PIGNN v2 / best baseline (blend) | 1.896 / 1.902 | 2.427 / 2.414 | 2.879 / 2.856 | 3.435 / 3.289 | 3.808 / 3.668 |
| Bengaluru 2026 (scored once): hybrid v2 / best baseline (LightGBM) | 6.175 / 6.174 | 7.454 / 7.454 | 8.210 / 8.215 | 8.887 / 8.890 | 9.552 / 9.568 |

- **The Bengaluru model replicates.** On London's untouched 2025 test it beats the best simple baseline (ridge regression) at 1–12 h. A LightGBM + attention blend beats it at every horizon, by 3–9%.
- **Journal test, 2026 (both cities, pre-registered, scored once).** ST-PIGNN v2 and its LightGBM hybrid do not beat the strongest baseline. Published spatio-temporal GNNs (DCRNN, Graph WaveNet) lose to LightGBM at every horizon. See [`london/docs/PROTOCOL_V4_RESULTS.md`](london/docs/PROTOCOL_V4_RESULTS.md).
- **What drives the forecasts.** Every model relies mainly on the station's own recent PM2.5. Wind is the most useful weather input.
- **Why the graph adds nothing.** The ST-PIGNN's graph gets raw distances in metres, which drown out the signal from neighbouring stations. That is why the real graph never beats a randomly rewired one. Scaling the edge input fixes this at 1–3 h.
- **Terrain.** Real terrain (bare-earth elevation, ridges, wind × slope) is modelled in every final model. It does not improve the forecasts. It does matter for routing: a flat-ground dose model under-counts what walkers and cyclists inhale by 12–14%.
- **Validated vs not.** The station forecasts are validated. Street-level concentrations and the exposure saved by routing are demonstrations. The earlier headline numbers (MAE 53.14, violation rate 1.404%) came from a leaky pipeline and are withdrawn.

## Repository layout

```
CAPSTONE_PROJECT_RECORD.md/.docx   complete project record (start here)
PROJECT_COMPLETE_RECORD.md         earlier version of the record, superseded
reports/                           Phase-2 report
start.sh, start.cmd                one-command launcher for the web app
bangalore/
  router/        FastAPI backend: live data, exposure field, slope-aware routing, audit trail
  app/frontend/  React + MapLibre web app
  gnn/ ingestion/ matcher/ shared/  ST-PIGNN, data pulls, map matching, shared config
  final_blr_results/  frozen research record (controlled validation V3-V5, terrain_v6)
  scripts/ notebooks/ results/      research scripts, notebooks and outputs
london/
  model/         protocols v1-v3, LightGBM, attention, terrain, explainability
  docs/ logs/    protocols, decisions, running experiment log
  notebooks/     walk-throughs with results (03 is the full one)
  results/       tables for every protocol
```

Raw data (LAQN observations, DEM rasters, CPCB downloads) and model weights stay out of git. The manifests, scripts and result tables needed to check every number are versioned.

## Development

```bash
cd bangalore
pip install "torch==2.8.*" --index-url https://download.pytorch.org/whl/cpu
pip install -e .[dev]
ruff check .
pytest
```

CI runs these steps on every pull request, plus `cargo test` for the Rust A* crate (`bangalore/router/rust_astar`). The lint covers the application code. The frozen research folders are excluded (see `bangalore/pyproject.toml`). Run London code from the repository root, as described in `london/logs/RESUME.md`.
