# Notebook-first experiment architecture — design only

**L1C operational amendment (2026-11-21):** Every future notebook must resolve dynamic input versions through the [forecast-origin information contract](../results/l1c/operational_information_contract.md), record first-publication/forecast-cycle evidence, and reject retrospective-only or unknown inputs in the strict operational primary track. The [L1C report](../results/l1c/L1C_REPORT.md) documents a current blocker; no notebook implementation or run is authorized by this amendment.

**L1B status:** no executable training notebooks, model code, split files, or checkpoints are created in this phase. `london/notebooks/` will be the canonical human-readable entry point when training is authorized; reusable implementations belong under `london/src/`, `london/scripts/`, and versioned `london/configs/` after L2 approval.

## Workflow contract

| Proposed notebook | Future purpose | L1B boundary |
|---|---|---|
| `00_data_exploration.ipynb` | Aggregate site/species/year availability | No concentration outcome-driven selection. |
| `01_data_integrity.ipynb` | Hashes, QA, identity and time checks | Read-only diagnostics. |
| `02_feature_engineering.ipynb` | Explain approved causal feature registry and missingness encoding | No final tensors now. |
| `03_graph_construction.ipynb` | Explain approved coordinate graph and wind geometry | No final graph now. |
| `10_persistence_baselines.ipynb` | Reproducible persistence references | No fitting now. |
| `11_statistical_baselines.ipynb` | Statistical fits | No fitting now. |
| `12_gru_baseline.ipynb` | Matched-input temporal neural control | No fitting now. |
| `13_stpignn_lambda0.ipynb` | Unregularized corrected backbone | No fitting now. |
| `14_stpignn_directional.ipynb` | Wind-directed penalty | No fitting now. |
| `15_stpignn_laplacian.ipynb` | Generic graph-smoothing control | No fitting now. |
| `20_station_density.ipynb` | Fixed-period, fixed-evaluation subset experiments | No subset set now. |
| `21_spatial_generalization.ipynb` | Unseen-location evaluation | No holdouts now. |
| `22_horizon_comparison.ipynb` | Registered 1/3/6/12/24 h comparisons | No evaluation now. |
| `30_results_summary.ipynb` | Read-only registered results and uncertainty | No results now. |

Each future model notebook must display model identity, feature registry and data/split versions, graph rule, hyperparameters and seeds, executable training call, training/validation history, checkpoint selection rule, evaluation protocol, artifact paths and exact reproduction command. It must **initiate meaningful training** through tested shared modules, not load a finished model as its entire experiment. Shared implementation and configuration avoid copied training loops. Notebook outputs remain small text/tables/plots; weights, predictions and data live in ignored artifact directories. No large binary output or raw LAQN records enter Git.

## Run manifest and restart behavior

One immutable run configuration yields one run ID/hash. A run manifest must record source Git SHA, configuration hash, raw/processed data manifest hash, split version/hash, location and feature registry versions, random seed, hardware, dependency versions, exact command/notebook, checkpoints and SHA-256, target/feature QA policy, status and timestamps. Write checkpoints atomically to a temporary file then rename; save optimizer/scheduler/RNG state, epoch, best validation metric and model state. A rerun checks hashes before resuming and refuses to resume with a changed config or data manifest. Completed run IDs are idempotent. JupyterHub disconnection or restart is handled by persisted checkpoints and rerunning the notebook, with no tmux dependency.

An approved split manifest will have separate train, validation and sealed independent-test access. Notebooks 10–15 select hyperparameters and checkpoints only with validation. A later evaluator reads frozen checkpoint IDs, common test station-hours and frozen metric definitions; it cannot write back selection. The results notebook reads the complete registered cell ledger, including failures. No notebook may open independent-test predictions during selection. For architecture and regularization isolation, input information, targets, station-hours, graph and seed schedule are matched. The PM-only persistence reference is explicitly a narrower-information benchmark.

## Gates before notebooks are implemented

1. Supervisor approves measurement/QA policy, station identity grouping, full feature registry, weather information set, split and holdout rule, graph, λ/control search, density subset generation and multiplicity plan.
2. L2 verifies leakage-safe time joins, source-unit conversion, train-only transforms, issue-time weather availability, immutable split manifests, common target masks and deterministic graph generation with focused tests.
3. Resource pilot uses synthetic or training-only data to estimate time/VRAM and resume behavior; the full comparison ledger and budget are frozen before test access.
4. Only separately authorized L3 creates and executes model notebooks.

The [protocol candidate](STPIGNN_LONDON_FULL_PROTOCOL_CANDIDATE.md) and [comparison matrix](EXPERIMENT_COMPARISON_MATRIX.md) define proposed scientific scope. This document describes the future software contract, not authorization to train.
