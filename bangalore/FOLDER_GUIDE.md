# Bangalore folder guide

This folder holds everything for the Bengaluru (Bangalore) ST-PIGNN research and the toxicity-aware routing app. It was created on 2026-12-05 by moving the former repository-root contents here. Files were moved with `git mv` or `mv`, so nothing was deleted or copied. Paths **inside** `bangalore/` are the same as they were at the old repository root. For example, `results/x.parquet` is still `results/x.parquet`, now relative to `bangalore/`.

**Run everything from `bangalore/` as the working directory.** For example: `cd ~/Capstone/bangalore && python -m scripts.benchmark_v2j`. The code finds its root as `bangalore/`: `src/stpignn/paths.py` uses `REPO_ROOT = parents[2]`, and most scripts use `Path(__file__).parents[N]`.

London lives separately in `../london/`, which is self-contained and was not changed.

## Top level

| Path | What it holds | Purpose |
|---|---|---|
| `README.md` | The original project README | Project overview: routing platform plus ST-PIGNN |
| `FOLDER_GUIDE.md` | This file | Map of the folder |
| `pyproject.toml` | Package config for `toxicity-nav` | `pip install -e .` from `bangalore/`; pytest and ruff settings |
| `docker-compose.yml` | Redis, API, ingestion and frontend services | `docker compose up` from `bangalore/` |
| `.env`, `.env.example` | Runtime secrets (untracked) and template | Read by `shared/config.py` from `bangalore/.env` |
| `.gitignore` | Bangalore ignore rules | The former root rules, re-anchored to `bangalore/` |
| `citywide_stpignn_best.pt` | Current best citywide ST-PIGNN checkpoint | Default checkpoint in `gnn/checkpoint.py` and `gnn/stpignn_inference.py`, and loaded by several scripts. Kept here because about 10 scripts reference it at the root. |
| `citywide_stpignn_checkpoint_STABLE.pt`, `citywide_stpignn_autosave.pt` | Stable and autosave citywide checkpoints | Referenced by `final_blr_results/final_three_pillars/reproducibility/build_checkpoint_manifest.py` |

## `data/` (2.2 GB, mostly untracked)

| Path | What it holds |
|---|---|
| `data/raw/` | Immutable source data: `airquality/` (station PM2.5 pulls), `stations/` (station metadata), `weather/`, plus targeted re-pull logs and events (`remap_2023_retry*`, `targeted_missing_pull*`). See `data/raw/README.md`. |
| `data/processed/` | Derived data: `airquality/`, `weather/`, `stations/`, `model_input/` (node-hourly feature tables), `tensors/` and `graph/` (model tensors and graph pickles), `gapfill/`, `audits/`, `evaluations/`, `checkpoints/`, `logs/`, `source_docs/`, and the calibration, holdout and training pair CSVs. Index: `data/processed/data_processed_index.md`. |
| `data/dem/` | `bangalore_srtm1.tif` (SRTM elevation for DEM studies) |
| `data/graphs/` | Bangalore road graph (`bangalore_utm.graphml`, node and edge parquet files) |
| `data/gnn/` | Legacy GNN `training/` and `checkpoints/` output |
| `data/sensors/` | Sensor cache |
| `data/cache/` | OSMnx/HTTP JSON cache (was the root `cache/`). Safe to regenerate. |
| `data/check_data.py`, `data/README.md` | Data sanity check and data notes |

## `scripts/` (97 files)

These are the research pipeline scripts. Run them as modules from `bangalore/`, for example `python -m scripts.<name>`. The suffix gives the research round: `_v2`, `_v2b`, `_v2c`, `_v2g`, `_v2h`, `_v2j` and so on, in chronological order. Script names group roughly as follows:

- `build_*`: build datasets, graph tensors and gap-fill layers
- `audit_*`, `check_*`, `diagnose_*`: data and parity audits
- `evaluate_*`, `benchmark_*`: model evaluation, LOSO and benchmarks
- `train_*`, `lambda_sweep_*`, `dem_study_*`, `conformal_*`: training sweeps and studies
- `run_*_supervised*.sh`, `run_supervised.sh`, `run_w7_supervised.sh`: restartable supervisors for long GPU runs. Their `cd` lines now point to `/home/jupyter-1nt23cb058/Capstone/bangalore`.
- `scripts/demos/`: `hpc_demo.py` (HPC inference demo) and `demo_test_run.py` (API smoke test)

## `final_blr_results/` (1.6 GB): frozen research record

This is the verified, hashed record of the Bengaluru research. **Treat it as read-only.** Its internal scripts refer to `final_blr_results/...` relative to `bangalore/`, which is why it keeps its name and location.

| Path | What it holds |
|---|---|
| `controlled_validation_v5/` | **Latest.** The V5 targeted evidence study: `FINAL_SCIENTIFIC_VERDICT.md`, `COMPLETE_MODEL_AND_BASELINE_REGISTER.csv` (all models' test MAE, RMSE and R²), `tables/` T1 to T8, `metrics/`, `predictions/`, `training/` (checkpoints), `statistical_analysis/`, `verification/` and `archives/` (verified ZIP) |
| `controlled_validation_v4_review_closure/` | V4 review-closure controls |
| `controlled_validation_v3/` | V3 causal-timestamp rebuild: baselines, neural models and penalty variants, with predictions and checkpoints |
| `ST_PIGNN_COMPLETE_RESEARCH_MONOGRAPH/` | Full research monograph |
| `final_research_v2r/` | Citywide and RGDR final research (v2r) |
| `final_routing_closure/` | Routing benchmark closure (v2t) |
| `final_three_pillars/` | Three-pillars study (Captum explainability, physics and routing) |
| `city_scale/`, `citywide_extension/` | City-scale (v2n) and extension (v2o to v2q) studies |
| `ieee_paper_evidence/`, `ieee_publication_assets*/`, `ieee_manual_figures/` | IEEE paper evidence, figures and tables |
| `second_city_handover/` and its `.zip` | Handover pack for the second-city (London) replication |
| `baselines/`, `physics_audit/`, `road_graph/`, `reproducibility/`, `repository_consolidation/`, `research_backup_exports/`, `archive/` | Supporting audits, manifests and archives |
| `FINAL_HANDOFF.md`, `V2N_*.md`, `repository_state_v2k.md` | Handoff notes from earlier rounds |

## `results/` (359 MB): working results from rounds v2 to v2j

- **Top-level files:** per-round metrics, predictions and run JSONs, for example `baselines_v2b_*`, `benchmark_predictions_h{1,3,6,12,24}_<model>_seed<N>_v2g/v2j.parquet`, `neural_*`, `loso_*` and `gate_*`.
- **`checkpoints_v2/`, `checkpoints_v2b/`, `checkpoints_v2c/`:** model checkpoints for those rounds.
- **`lambda_predictions_v2g/`, `lambda_predictions_v2j/`, `conformal_predictions_v2h/`:** sweep outputs.
- **`codex_log/`:** the earlier agent run log. `RESUME.md` and `runs/` hold the supervisor logs.
- **`research_audit_r1/`:** audit round 1.
- **`legacy_citywide/`:** older citywide audit CSV and parquet files and the 64-cluster performance report, previously at the root.

## `notebooks/`

| Path | What it holds |
|---|---|
| `production/` | Notebooks used for results: `stpignn_v1.ipynb`, `cluster_working.ipynb`, `evaluated_wind_advection.ipynb` and the DEM ablation report |
| `drafts/` | Exploratory notebooks (EDA, GCN trials, Gale-Shapley, A* benchmarks) |
| `results/` | Notebook output: cluster heatmaps, comparisons, metrics and explainability reports |
| `models/` | Notebook model export (`phase_11_1_final`) |
| `*jumpdiffusion_graphode*` | Jump-diffusion graph-ODE experiments |

Many notebooks contain old absolute paths (`/home/jupyter-1nt23cb058/Capstone/...`). They are historical. Add `/bangalore` to the path before re-running one.

## Code packages (importable from `bangalore/`)

| Package | Purpose |
|---|---|
| `src/stpignn/` | Research ST-PIGNN library: `data_v2`, `models_v2` and `models_v3`, `physics_v2`, `station_graph`, `evaluation`, `rgdr*`, `explain`, `legacy_*`, `paths` |
| `gnn/` | Production GNN: checkpoint loading and ST-PIGNN inference |
| `ingestion/` | Live AQICN and weather ingestion into Redis |
| `matcher/` | Gale-Shapley route and user matching |
| `router/` | FastAPI routing API (`router/api`), edge cost, inhalation model and the Rust A* in `router/rust_astar` |
| `shared/` | Shared config (`shared/config.py` reads `bangalore/.env`) and utilities |
| `tests/` | Research unit tests: `python -m pytest tests` |
| `configs/` | YAML configs for data and gate rounds (`data_v2*.yaml`, `gate_v2*.yaml`, `benchmark_v2g.yaml`, `loso_v2.yaml`, `audit_canonical.yaml`) |

## `app/`

- `app/frontend/`: React + MapLibre routing UI. Start the whole app with `./start.sh` at the repository root (`launch.py` here); see `app/README.md`.
- `app/requirements.txt`: backend runtime dependencies installed by the launcher
- `app/windows_setup/`: Windows setup helpers

## `docs/`

These are the project documents. They include the architecture docs (`ARCHITECTURE*.md`), physics (`PHYSICS.md`), training (`TRAINING_ST_PIGNN.md`), the model card, scaling and scaler evaluation, testing and test scenarios, the evaluation method and the backtest summary. Also here are documents that used to sit at the root: `claude_paper.md` (paper draft), `DATA_PROCESSED_GUIDE.md`, `INTEGRATION_GUIDE.md`, `Methodology_Amendment_March_2026.md`, `REPO_STRUCTURE.md` (pre-reorganization, now outdated), `ST_PIGNN_Ablation_Results_Nov2026.md` and `ST_PIGNN_additional_eval_23oct2026.md`. Per-zone reports are in `per_zone_report/`.

## `figures/`

Figures for the paper (`*.pdf`), `cluster_map.png`, the plume image, Bengaluru pulse animations (`*.mp4`) and `daily_pulse_frames/` (the animation frames).

## `logs/`

Loose logs that used to sit at the root (`uvicorn.log`). Run logs for research rounds stay with their results in `results/codex_log/runs/` and `final_blr_results/*/logs/`.

## `deprecated/` (180 MB): kept, not deleted

| Path | What it holds | Why deprecated |
|---|---|---|
| `checkpoint_backups/` | 14 `citywide_stpignn_*.pt.bak_<timestamp>` files | Automatic backups of the root checkpoints |
| `stray_files/` | `np`, `pa`, `pd`, `time`, `torch`, `json` | PostScript screenshots, most likely created by running `import numpy as np` (and similar) in bash, where ImageMagick's `import` command took a screenshot. Not data. |
| `scratch_notebooks/` | `Untitled.ipynb`, `Untitled1.ipynb` | Scratch notebooks |
| `duplicate_outputs/Capstone_nested/` | The old nested `Capstone/Capstone/notebooks/results/` folder | Duplicate notebook output written with the wrong working directory |
| `old_docs/` | `REFACTORING_CHECKLIST.md`, `FULL_FILE_TREE.txt`, `changesmarch.readme`, `research_audit_r1.zip` | Outdated notes and file tree |
| `build_artifacts/` | `toxicity_nav.egg-info/` | Generated by `pip install -e .` |

You can delete anything in `deprecated/` once you're sure you don't need it.

## Known path caveats after the move

- Historical logs, `execution_manifest.json` files and frozen reproducibility records still mention `/home/jupyter-1nt23cb058/Capstone/...`. They are records of what ran at the time and were deliberately left unchanged. Two frozen scripts hardcode the old root: `final_blr_results/ieee_paper_evidence/reproducibility/create_verified_archive.py` and `build_manifest.py`. Pass `/bangalore` if you ever re-run them.
- CI (`.github/workflows/ci.yml` at the repository root) now runs the Python job in `bangalore/` and points Cargo at `bangalore/router/rust_astar/Cargo.toml`.
- The shared virtualenv stays at `../.venv/`.
