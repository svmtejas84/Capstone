# London protocol v2: stronger candidate models (2026-12-06)

**Status: post-test, exploratory.** Protocol v1 scored 2024 once (`results/protocol_v1/analysis_test.md`). The Bengaluru GINEConv-GRU beat ridge at every horizon, but the graph, the daily-lag input and the wind penalty added nothing measurable. Protocol v2 asks a different question: **can a stronger model do better than the v1 model on the same data?** These candidates were designed after the 2024 result was known (the attention model exists *because* the fixed 4-NN graph did not help). So any 2024 number for a v2 model is labelled **post-test** and is supporting evidence only. A clean confirmation needs a year nobody has looked at (2025, see the end).

Decided by Claude on 2026-12-06 under Tejas's standing instruction to make the best call and proceed. Written before any v2 model was fitted.

## What stays the same as v1

Data, arrays and SHA-256 (`london_v1_causal_arrays.npz`), 21 stations, train 2021–22, validate 2023, 24 h embargo, issue-time rule (pollutant inputs from hours ≤ c − 1), horizons 1/3/6/12/24 h, the scored (hour, station) pairs, MAE in µg/m³, seeds 11/23/37/51/79, 7-day block bootstrap (2,000) and 7-day sign-flip test with Holm. A candidate is always compared with the v1 model on **exactly the same pairs**.

## Candidates

| ID | Model | What is chosen on 2023 validation | Fits |
|---|---|---|---|
| **C1 `lgbm`** | LightGBM per horizon on tabular features of the issue hour: the 16 v1 channels, PM2.5 lags 0–23 h, PM10/NO2 lags, 6/24 h PM2.5 rolling statistics, PM2.5 at T−24 and T−48 when causal, network median and 4-NN mean PM2.5, 6 h mean weather, target-time calendar (hour, weekday, day of year), station ID. Target is the same log residual over the last observed value (the anchor) that the neural models predict. Missing values stay missing (LightGBM handles NaN); nothing is imputed. | objective (L2 or L1 on the log residual) × leaves (31 or 127), and the number of trees (early stopping on validation MAE in µg/m³, the same rule the neural models use for epochs). Seed 11 for the grid, then 5 seeds of the chosen setting. | CPU only |
| **C2 `attn`** | Spatio-temporal attention: each station's lookback window goes through a shared GRU, then 2 layers of 4-head self-attention **across all 21 stations** with a learned station embedding, then a head that predicts the log residual over the anchor (zero-initialised, so training starts at persistence). The model learns which stations matter, instead of being given a 4-NN graph. | lookback L ∈ {24, 48} h × learning rate ∈ {3e-4, 1e-3, 3e-3}, seed 11 per horizon; then 5 seeds of the chosen setting. Same epochs, early stopping, weight decay and clipping as v1. | 30 grid + 20 seeds |
| **C2 control `attn_self`** | The same network at the same chosen setting, but each station may only attend to itself. | nothing new | 25 |

`attn` vs `attn_self` is the v2 version of RQ1: does information from other stations help once the model can choose which stations to use?

## Comparisons (all on 5-seed ensembles, A − B in MAE)

1. `lgbm` vs v1 model (`graph/original`), per horizon.
2. `attn` vs v1 model, per horizon.
3. `attn` vs `attn_self`, per horizon.
4. Each candidate vs ridge, per horizon.

Each comparison family gets its own Holm correction across horizons. Labels follow v1: "A better" = CI below 0 and Holm p < 0.05 (and 5/5 seeds better for the vs-baseline family), "B better" = the reverse, otherwise inconclusive.

**On 2023 validation** these comparisons are reported, but validation also chose each model's settings and stopping point, so they are optimistic for every model (v1 included, since v1 also chose LR and epoch on validation). They decide which candidates go forward, not whether they are better.

**On 2024 (post-test)** the same tables are produced once, after `results/protocol_v2/VALIDATION_SELECTION.json` is committed, and every table is headed "post-test". The v2 code refuses to read 2024 before that file exists.

## Clean confirmation on 2025 (planned, not yet possible)

2025 has not been looked at by any model. Once 2025 ERA5 is in (queued through `london/update.sh`) the frozen v2 selection (models trained on 2021–22, chosen on 2023) is scored on 2025 once, against the v1 model and ridge, on the stations of the 21 that have at least 50% valid ratified PM2.5 in 2025. No refitting and no further choices happen after 2025 is opened. The 2025 network is thinner (HP1 has no 2025 data), so the station list is fixed by coverage before any 2025 concentration is examined.

## Compute

LightGBM runs on CPU. The attention grid and seeds (75 GPU fits) run on the shared V100 only after Tejas OKs it, restart-safe like v1.
