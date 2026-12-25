# London experiment log (protocol v1)

A running record of what was run, when, on which data, and what came out. Newest entries at the bottom. Times are UTC. Each entry says whether test-year (2024) data was touched; until the test unlock entry, it never is.

How to read the other logs:
* `logs/runs/protocol_v1_training.log` — raw output of the training process (one JSON line per finished fit).
* `data/processed/model/protocol_v1/training/<stage>/<cell>/` — per fit: `epochs.json` (validation curve), `best.pt`, `COMPLETE.json` (scores and SHA-256 hashes). Not in git (model weights).
* `results/protocol_v1/` — committed aggregates: `network.csv`, `arrays_summary.json`, `lr_selection.json`, `baselines_validation.json`, later `VALIDATION_SELECTION.json` and test results.
* `notebooks/01_london_replication_training.ipynb` — explains each step and shows progress live.

---

### 2026-12-06 04:47 — Protocol v1 frozen
`docs/LONDON_PROTOCOL_V1.md` closes all 15 open decisions (network, QA, channels, split, causal rule, graph, penalties, statistics). Decided from coverage masks and metadata only; no concentration outcome looked at. Tejas delegated the decisions ("take the best call and proceed"). Commit `c6cf843`. Test touched: no (2024 coverage mask used for station eligibility only, as the protocol allows).

### 2026-12-06 04:47 — Model arrays built
`model/build_arrays.py` → `london_v1_causal_arrays.npz`, shape [35064 h, 21 stations, 16 channels], SHA-256 `940122ce8052ba41…`. Normalisation statistics from 2021–22 only. Observed PM2.5 targets: train 295,814, validation 163,736, test 166,694. Test touched: no (values stored, never read by any training or selection code; `batches('test')` is locked).

### 2026-12-06 04:50 — Training context and driver
`model/context.py` (data, graph, wind masks, test lock) and `model/train.py` (stages, restart-safe cells). Smoke test: all 6 graph variants give finite loss and gradients; 43,585 parameters; 84 arcs. Commit `b63e1f5`.

### 2026-12-06 ~07:00 — Validation baselines scored
`model/baselines.py --split validation` → `results/protocol_v1/baselines_validation.json`. Ridge is the best baseline at every horizon on 2023 validation: MAE 2.266 (1 h), 2.917 (3 h), 3.402 (6 h), 3.699 (12 h), 3.789 (24 h) µg/m³. Persistence: 2.298, 3.115, 3.876, 4.556, 4.672.

### 2026-12-06 07:02 — Training campaign started
`python -u london/model/train.py --stage all` (pid 1151043) on the V100, approved by Tejas ("ok lets do it"). About 220 fits planned. Each fit takes 30–60 s.

### 2026-12-06 07:17 — Verdict rule fixed
"Does the Bengaluru model work with rich data?" rule appended to the protocol: 5-seed ensemble vs best validation-chosen baseline per horizon, 2024 paired MAE difference, 7-day block bootstrap (2,000), Holm across horizons; "works" = CI below 0 and 5/5 seeds better. Fixed when only baseline validation scores and early learning-rate epochs were visible. Commit `07ef9c0`.

### 2026-12-06 07:26 — Learning-rate stage complete (20 fits)
Rule: seed 11, original graph, no penalty, lowest validation MAE (ties to lower LR). Selected LR: 1e-3 at 1, 3, 6 and 12 h; 3e-4 at 24 h. Best validation MAE per horizon (single seed): 2.059, 2.630, 3.118, 3.451, 3.704 µg/m³. That is below ridge at every horizon on validation (by 0.21, 0.29, 0.28, 0.25, 0.09). This is validation only and one seed; the verdict waits for 2024 with CIs. → `results/protocol_v1/lr_selection.json`.

### 2026-12-06 07:27 — Graph stage started (RQ1 + main verdict, 75 fits)

### 2026-12-06 08:06 — Graph stage complete (75 fits)
5-seed mean validation MAE (µg/m³), original / rewired / self_loops: 1 h 2.062 / 2.061 / 2.065; 3 h 2.640 / 2.639 / 2.669; 6 h 3.118 / 3.115 / 3.175; 12 h 3.448 / 3.449 / 3.598; 24 h 3.695 / 3.696 / 3.794. Original beats ridge on validation at every horizon (2.266, 2.917, 3.402, 3.699, 3.789). Neighbours help over self-loops, most at 12–24 h, but the degree-preserving rewired graph matches the real geography. Validation only; RQ1 is decided on 2024 with CIs.

### 2026-12-06 08:06 — Lag stage started (RQ2, 25 fits)

### 2026-12-06 ~09:15 — Lag, cross and fairness stages complete (campaign finished, 220 fits)
All on 2023 validation, 5-seed means (µg/m³). 8 of 220 cells reached the 30-epoch cap (kept, as the protocol says).
* **Lag (RQ2):** lag24 vs original: 1 h 2.052 vs 2.062; 3 h 2.621 vs 2.640; 6 h 3.083 vs 3.118; 12 h 3.445 vs 3.448; 24 h 3.690 vs 3.695. Small gain, largest at 3–6 h.
* **Cross (6 h):** lag24 3.083, lag24_rewired 3.080, lag24_self_loops 3.152. Same pattern as the graph stage: neighbours help, real geography no better than rewired.
* **Fairness (RQ3, 6 h), MAE at λ = 0.06 / 0.3 / 1.0:** actual_wind 3.114 / 3.125 / 3.143; within_month_shuffle 3.115 / 3.123 / 3.151; full_shuffle 3.113 / 3.124 / 3.144; reverse_wind 3.117 / 3.126 / 3.160; constant_north 3.121 / 3.143 / 3.154; laplacian 3.115 / 3.130 / 3.186. No penalty (graph stage): 3.118. Every family is best at the smallest λ, and real wind is indistinguishable from fake wind on validation.
Test touched: no. Next: commit `VALIDATION_SELECTION.json`, then score 2024 once.

### 2026-12-06 09:30 — Selection and analysis code ready (test still locked)
`model/write_selection.py` (dry run prints the selection; `--write` creates `VALIDATION_SELECTION.json`, which unlocks test), `model/score_test.py` (scores every committed cell on 2024 once, hash-checked) and `model/analyze.py` (5-seed ensembles, 7-day block bootstrap CIs, 7-day sign-flip p, Holm). Dry-run selection: ridge is the comparator at all horizons; every penalty family selects λ = 0.06.
Code path checked on **validation** predictions (re-scored from `best.pt`, matching each `COMPLETE.json` MAE). The validation ensemble beats ridge at every horizon (−0.12 to −0.32 µg/m³, CIs below 0, 5/5 seeds). Validation was used for selection, so this is optimistic and is not the verdict. Waiting for Tejas: unlock 2024 now, or add candidate models first.

### 2026-12-06 09:35 — Selection committed, then 2024 scored once
Tejas: "let's finish scoring now". `VALIDATION_SELECTION.json` committed as `b6fce10` (local; not yet pushed because pushes need Tejas's explicit "push"). Then `score_test.py` scored the 140 committed cells, `baselines.py --split test` scored the baselines, and `analyze.py --split test` ran. Full tables: `results/protocol_v1/analysis_test.md`. Test touched: **yes, once**. Anything after this point is post-test.

**Verdict (Bengaluru GINEConv-GRU, 5-seed ensemble vs ridge, 2024):** **works at all five horizons.** MAE difference (µg/m³, 95% block-bootstrap CI): 1 h −0.179 [−0.246, −0.127]; 3 h −0.221 [−0.288, −0.159]; 6 h −0.232 [−0.316, −0.150]; 12 h −0.184 [−0.272, −0.098]; 24 h −0.102 [−0.165, −0.042]. Holm p = 0.0005 everywhere; 5/5 seeds beat ridge at every horizon. Relative gain 8% at 1 h, 7% at 3–6 h, 5% at 12 h, 3% at 24 h.
**RQ1 graph:** inconclusive everywhere. The real London graph is indistinguishable from a degree-preserving rewired graph (|Δ| ≤ 0.008), and not reliably better than self-loops.
**RQ2 daily lag:** inconclusive everywhere (|Δ| ≤ 0.011); the small validation gain did not carry to 2024.
**RQ3 wind penalty:** inconclusive. Real wind is 0.008–0.020 better than each fake-wind control in point terms, but no difference survives Holm; versus no penalty, −0.002.
**Reading:** the model's advantage over strong simple baselines is real and replicates with rich data, but it comes from the learned temporal model on multi-pollutant and weather inputs, not from the graph topology, the daily-lag channel or the wind physics.

---

## Protocol v2: stronger candidates (post-test, exploratory)

### 2026-12-06 ~10:00 — Protocol v2 written before any v2 fit
`docs/LONDON_PROTOCOL_V2.md`. Two candidates on the v1 arrays, splits and scored pairs: **C1 LightGBM** (lag, rolling, network and weather features; per horizon; objective × leaves chosen on 2023, trees by early stopping on validation MAE) and **C2 attention** (shared GRU per station + 2 layers of self-attention across all 21 stations, 24/48 h lookback; lookback × LR chosen on 2023), plus the **attn_self** control. Both use 5 seeds. Because both were designed after v1's 2024 result, any 2024 score is labelled **post-test**; the clean check is 2025. v2 code refuses 2024 until `results/protocol_v2/VALIDATION_SELECTION.json` exists. Code: `model/lgbm.py`, `model/attention.py`, `model/train_v2.py`, `model/compare_v2.py`, `model/monitor_v2.py`; notebook `notebooks/02_london_stronger_candidates.ipynb` (built by `build_02.py`). `context.py` gained an optional `history` argument (default unchanged, so v1 is unaffected). Test touched: no.

### 2026-12-06 ~10:05 — Attention smoke and timing (GPU, 2 fits)
Smoke passes for L24, L48 and self-only: finite loss and gradients, 99,009 parameters, untrained model equals persistence exactly. Timing fits at 6 h, seed 11, LR 1e-3 (these are the real grid cells and will be reused): L24 validation MAE 3.103 (24 s), L48 3.076 (42 s); v1 seed 11 at 6 h was 3.135. The attention curves are noisier and start overfitting around epoch 7–10, so the epoch-10 selection floor inherited from v1 may cost it a little; kept for parity. Full campaign (73 more fits, ~45 min) waits for Tejas's GPU OK.

### 2026-12-06 ~10:05 — LightGBM campaign started (CPU)
`python -u london/model/lgbm.py --stage all` in the background (16 threads), log `logs/runs/protocol_v2_lgbm.log`. 84 features, ~294k training rows per horizon, 15–25 s per fit. Causality spot check: the T−24 feature is all-missing at h = 24, as it must be. First grid (1 h, seed 11): l2/31 1.957, l2/127 1.952, l1/31 1.945, l1/127 1.945 µg/m³, against the v1 5-seed mean of 2.062 and ridge 2.266 on 2023. Validation only.

### 2026-12-06 — LightGBM campaign complete (45 fits, CPU)
5-seed mean validation MAE (µg/m³) on 2023, LightGBM / v1 model 5-seed mean / ridge: 1 h 1.943 / 2.062 / 2.266; 3 h 2.524 / 2.640 / 2.917; 6 h 2.947 / 3.118 / 3.402; 12 h 3.341 / 3.448 / 3.699; 24 h 3.670 / 3.695 / 3.789. LightGBM is ahead of the v1 model by 0.11–0.17 at 1–12 h and 0.03 at 24 h. Validation chose settings and trees for both, so this is optimistic; bootstrap comparison follows once the attention model is trained. Test touched: no. At the time of this entry another user was using the V100 (88%, 7.9 GiB), so the attention campaign has not started.

### 2026-12-06 12:34 — Attention campaign started (GPU)
Tejas: "go". `python -u london/model/train_v2.py --stage all` (pid 1190569), log `logs/runs/protocol_v2_attn.log`, sharing the V100 with another user (~75 s per fit, ~1.5 h for 73 fits). First grid cell (1 h, L24, LR 3e-4, seed 11): validation MAE 1.905, reached the 30-epoch cap (kept, as in v1).

### 2026-12-06 ~13:50 — Attention campaign complete (75 fits) and validation comparison
Chosen per horizon (seed 11 grid): 1 h L48 LR 1e-3; 3 h L24 3e-4; 6 h L48 3e-4; 12 h L24 3e-4; 24 h L24 3e-4. 5-seed ensembles on 2023 validation, MAE (µg/m³), v1 / LightGBM / attention / attention self-only: 1 h 2.048 / 1.938 / 1.863 / 2.001; 3 h 2.617 / 2.517 / 2.520 / 2.586; 6 h 3.081 / 2.938 / 3.046 / 3.040; 12 h 3.414 / 3.330 / 3.410 / 3.385; 24 h 3.670 / 3.665 / 3.707 / 3.648. Bootstrap + Holm (`results/protocol_v2/analysis_validation.md`): LightGBM beats v1 at 1–12 h (not 24 h); attention beats v1 at 1 and 3 h only; attention beats its self-only control at 1 and 3 h, so other stations help at short horizons and not beyond 6 h. Validation chose settings for all models, so this is optimistic. Test touched: no.

### 2026-12-06 — v2 selection committed
`compare_v2.py select --write` → `results/protocol_v2/VALIDATION_SELECTION.json` (LightGBM settings and model hashes, attention lookback/LR and checkpoint hashes). Committed before any v2 model reads 2024.

### 2026-12-06 ~14:05 — Post-test 2024 scoring of v2 candidates (POST-TEST)
After the selection commit `309286b`: `lgbm.py --split test`, `compare_v2.py predict --split test`, `compare_v2.py analyze --split test` → `results/protocol_v2/analysis_test.md`. 5-seed ensembles, MAE (µg/m³), v1 / LightGBM / attention / self-only: 1 h 2.097 / 1.984 / 1.897 / 2.046; 3 h 2.656 / 2.576 / 2.576 / 2.626; 6 h 3.111 / 3.044 / 3.105 / 3.099; 12 h 3.506 / 3.487 / 3.540 / 3.488; 24 h 3.782 / 3.776 / 3.858 / 3.768.
* **LightGBM beats v1** at 1, 3, 6 h (−0.11, −0.08, −0.07, Holm p ≤ 0.007); tie at 12 and 24 h.
* **Attention beats v1** at 1 h (−0.20, 10% lower MAE) and 3 h (−0.08); tie at 6–24 h.
* **Attention vs self-only:** other stations help at 1 and 3 h; at 12 and 24 h the self-only control is *better* (+0.05, +0.09, Holm p < 0.05), so full cross-station attention overfits at long horizons.
* Mean layer-1 attention (6 h, seed 11) is unrelated to distance (r = 0.05), consistent with v1's finding that real geography is no better than a rewired graph.
* All three models beat ridge at 1–12 h; at 24 h only v1 and LightGBM do (attention 2/5 seeds).
**Reading (post-test, supporting only):** a better model gains 4–10% over v1 at 1–6 h; nothing beats v1 at 12–24 h. Cross-station information is useful only at the shortest horizons, and the model does not use it along geographic lines. The clean test is 2025 with these frozen models.

---

## Protocol v3: all data, every model, clean 2025 test

### 2026-12-06 14:05 — Plan and go
`docs/LONDON_PROTOCOL_V3.md` (commit `979d15e`, network rule amended 14:10 before any data was read). Tejas: "full control on this plan, do what's best. go". Train 2021–23, validate 2024, test 2025 once. Primary question: does the LightGBM + attention blend beat the Bengaluru model on 2025?

### 2026-12-06 14:10–15:00 — Data
Pipeline universe widened from 27 to the 71 LAQN sites with PM2.5 observed in 2021 or later (`pipeline/config.json`). `london/update.sh`: 379 station-years pulled (189 final), ERA5 70/70 months processed (2021 to Oct 2026), cleaned dataset rebuilt for 2021–2026. Several long-running sites (for example WM0, TD5) published PM2.5 only as provisional and never ratified, so they have no valid hours under the R-only rule.

### 2026-12-06 15:25 — Network from masks (`model/select_network_v3.py`)
71 sites → **42 in the network** (≥ 25% valid in 2021–23), **25 scored on 2024**, **13 scored on 2025** (v1's 21 would have given 10). Sites opened in 2024–25 (for example IS6, TH5, TH7, WM6, BT8) have no training history and stay out by the pre-set rule. `results/protocol_v3/network.csv`, `network_all_sites.csv`.

### 2026-12-06 15:28 — v3 arrays
`LONDON_PROTOCOL=v3 build_arrays.py` → `[43824 h, 42 stations, 16 channels]`, SHA-256 `06d28ca5…`, statistics from 2021–23. Observed targets: train 771,330 (2.6× v1), validation 214,866, test 131,389. Tests pass (`tests/test_protocol_v3.py`: split, causal lag, scored-station masks, 2025 lock). Smoke passes for all 6 GINEConv-GRU variants (168 arcs) and 3 attention variants.

### 2026-12-06 15:30 — Campaign started
`london/model/run_v3.sh` (restart-safe): GPU runs the GINEConv-GRU stages then attention; CPU runs baselines then LightGBM. Ridge on 2024 validation: 2.402, 2.960, 3.406, 3.736, 3.919 µg/m³ (1–24 h). Test touched: no.

### 2026-12-06 22:25 — v3 campaign complete (295 GPU fits + 45 LightGBM fits) and 2024 validation results
All on 2024 validation, 5-seed ensembles, MAE µg/m³ (1/3/6/12/24 h). Ridge 2.402/2.960/3.406/3.736/3.919. Bengaluru model 2.128/2.683/3.117/3.478/3.768 (beats ridge everywhere, 5/5 seeds). LightGBM 2.010/2.579/3.042/3.479/3.764. Attention 1.907/2.532/3.062/3.449/3.741. **Blend 1.906/2.516/3.010/3.422/3.717**, better than the Bengaluru model at every horizon on validation (−0.22 to −0.05, Holm p ≤ 0.016). RQ1–RQ3 for the Bengaluru model: all inconclusive on validation, as in v1. Attention beats its self-only control at 1 and 3 h only. Validation chose settings for every model, so these are optimistic. `results/protocol_v3/analysis_validation.md`, `comparisons_validation.md`. Test touched: no.

### 2026-12-06 ~22:35 — v3 selection committed and pushed before any 2025 read
`compare_v2.py select --write` → `results/protocol_v3/VALIDATION_SELECTION.json`: Bengaluru-model LRs, λ per penalty family, ridge as the comparator at every horizon, 140 test cells with hashes, LightGBM settings and model hashes, attention lookback/LR and checkpoint hashes, blend weights (LightGBM share 0.1/0.3/0.6/0.4/0.4), 13 scored 2025 stations. Its statement was corrected from the v1 wording before commit (`write_selection.py` now protocol-aware).

### 2026-12-06 ~22:50 — 2025 scored once (clean test)
After the pushed selection `e8921b9`: `score_test.py` (140 cells), `baselines.py --split test`, `lgbm.py --split test`, `compare_v2.py predict --split test`, `analyze.py --split test`, `compare_v2.py analyze --split test`. 13 scored stations. Test touched: **yes, once**. Tables: `results/protocol_v3/comparisons_test.md`, `analysis_test.md`.

MAE µg/m³, 5-seed ensembles (1/3/6/12/24 h): ridge 3.169/3.453/3.988/4.355/4.558; Bengaluru model 2.343/2.942/3.489/3.975/4.502; LightGBM 2.225/2.795/3.339/3.877/4.351; attention 2.141/2.859/3.430/3.921/4.452; **blend 2.136/2.794/3.322/3.848/4.354**.
* **Primary (blend vs Bengaluru model): blend better at all 5 horizons**, −0.207/−0.148/−0.167/−0.127/−0.148 (−9%, −5%, −5%, −3%, −3%), every CI below 0, Holm p = 0.0005.
* **Replication (Bengaluru model vs ridge): works at 1–12 h** (5/5 seeds, CI < 0); inconclusive at 24 h (−0.056, CI [−0.187, +0.063]).
* LightGBM beats the Bengaluru model at all horizons; attention at 1, 3 and 24 h. Attention beats its self-only control only at 1 h.
* **RQ1 graph:** no benefit; the rewired graph is slightly *better* at 6 h (+0.012, Holm p = 0.001). **RQ2 daily lag:** small gains at 3, 6 and 24 h (−0.03 to −0.04, ~1%). **RQ3 wind:** real wind beats constant-north and within-month-shuffle masks by 0.01–0.02 but not the other controls or no penalty.
**Reading:** the clean 2025 test confirms the v2 post-test pattern and extends it: a LightGBM + attention blend is 3–9% better than the Bengaluru model at every horizon, while the Bengaluru model's graph adds nothing and its physics penalty adds at most 0.5%.

### 2026-12-07 02:24 — v3 addition: 2025 with forecast weather instead of ERA5
Asked by Tejas ("as an addition not a replacement"). `model/forecast_weather.py` fetched archived ECMWF IFS 0.25° forecasts (Open-Meteo, CC BY 4.0; raw JSON in `data/raw/meteorology/forecast_openmeteo/`, not in git) for 2024–25 and built two arrays where only the six weather channels change: `ifs_stitched` (latest run, lead 0–6 h) and `ifs_day1` (previous day's run, lead 24–30 h). Per-station mean offset vs ERA5 on 2024-03..12 removed (not precipitation); surface pressure needed it (about 0.47 SD terrain offset). Metadata and hashes: `results/protocol_v3/london_v3_weather_*.json`.
Frozen v3 models rescored with `LONDON_WEATHER=<name>` (no refit, no reselection; outputs carry the weather name, ERA5 files untouched); log `logs/runs/v3_weather_rescore.log`. Comparison: `model/weather_sensitivity.py` → `results/protocol_v3/weather_sensitivity_test.md`.
* Forecast weather costs each model at most about 1% MAE (largest +0.047 µg/m³, +1.3%, Bengaluru model at 6 h); most horizon × model cells are inconclusive vs ERA5. The previous day's forecast is no worse than the latest run.
* Blend MAE 1/3/6/12/24 h: ERA5 2.136/2.794/3.322/3.848/4.354; ifs_stitched 2.142/2.803/3.351/3.876/4.351; ifs_day1 2.146/2.805/3.349/3.871/4.348.
* **All 2025 conclusions hold under both forecasts:** blend beats the Bengaluru model at all 5 horizons (Holm p = 0.0005); Bengaluru model beats ridge at 1–12 h, inconclusive at 24 h. Only change: attention vs Bengaluru model at 24 h goes from "A better" to inconclusive.
**Reading:** the "perfect weather" caveat costs about 1% here, because over 1–24 h the models rely mainly on recent PM2.5.

### 2026-12-07 04:37 — Explainability of the final models (London v3 and Bengaluru V5)
Asked by Tejas ("have we established explainability via integrated gradients or other suitable measures? if not finish that too"). Before this, Captum IG existed only for old Bengaluru v2c/v2r checkpoints (9–18 examples) and the MLP/TCN baselines; no final model was explained.
Code: `model/explain_core.py` (Integrated Gradients via Captum with the average training window as baseline and a completeness check; permutation importance in µg/m³; GINEConv edge-term diagnostic), `model/explain_v3.py` (London: ST-PIGNN, attention, LightGBM with TreeSHAP), `bangalore/scripts/explain_v5_final.py` (Bengaluru V5 lag24). Frozen models, 5 seeds, nothing refitted. London: 384 random 2025 issue hours, same for every model; Bengaluru: 384 test issue hours. Logs `logs/runs/v3_explainability.log`, `bengaluru_v5_explainability.log`; tables `results/protocol_v3/explainability.md`, `bangalore/results/explainability_v5_final/explainability.md`.
* Own recent PM2.5 is about half of every model's accuracy (scrambling it raises MAE 46–74% in London). Wind is the most useful weather input (+12–14% MAE at 3–12 h). 62–78% of IG attribution sits in the last 3 hours of the window.
* **ST-PIGNN uses no neighbour information in either city**: IG 100.0% on the forecast station; swapping all other stations' inputs changes MAE by 0.000. Cause: GINEConv edge attribute is raw distance in metres; the edge term is ~3,800× (London) / ~6,200× (Bengaluru) the sender embedding and 55% of message units are always off. Explains RQ1 (real graph = rewired). Fix for future work: scaled edge features.
* Attention uses other stations: scrambling them raises MAE +52% at 1 h, +24% at 6 h, +6% at 24 h; attention weights near uniform, weakly related to distance (ρ 0.06–0.24).
* Bengaluru final model: daily lag carries 6–21% of MAE; weather and co-pollutants ≤ 3%.
IG completeness error ≤ 0.06 z units (mean ≤ 0.002). Descriptive, not causal.

### 2026-12-07 13:10 — Terrain study: real terrain in every final model, both cities, and slope-aware routing
Asked by Tejas ("did we use the DEM? has elevation been utilised for upwind and downwind dispersions? ... make sure we are actually modelling real life terrain"). Audit: elevation was only a static per-station channel (London's from a building-including DSM); edges, the wind penalty and routing were flat. Full write-up: `docs/TERRAIN_STUDY.md`.
Built bare-earth terrain (`model/terrain.py`; London = ground-filtered GLO-30 because the EA LiDAR DTM service returns HTTP 429; Bengaluru = SRTM): station elevation, TPI 500 m / 2 km, per-pair height difference, grade and ridge barrier. Three equal-size variants per model: `tscaled` (km distance + hourly wind on edges, no terrain), `terrain` (+ real terrain and hourly wind × grade), `terrain_shuffled` (terrain on the wrong stations). Fits: London ST-PIGNN 75, attention 50 (terrain pair bias), LightGBM 75 (upwind features); Bengaluru V5 lag24 75. Logs `logs/runs/protocol_v3_terrain.log`, `protocol_v3_lgbm_terrain.log`, `bangalore/final_blr_results/terrain_v6/logs/train.log`. Restarts: a container restart and two background time limits interrupted the campaign; every stage resumed from its checkpoints. One fix: PyTorch 2.8's TransformerEncoderLayer inference fast path returns NaN with a per-sample float mask; `terrain_models.py` disables it.
* **Real vs shuffled terrain: inconclusive in every model and horizon** (London 2024 validation within ±0.02 µg/m³; Bengaluru validation and test likewise). Terrain does not improve station forecasts in either city.
* **ST-PIGNN scaled edges vs raw-metre edges (London): −0.076 at 1 h (5/5 seeds, Holm p < 0.001) and −0.054 at 3 h on 2024; −0.071 / −0.072 on 2025 post-test.** Fixing the edge input lets the graph use neighbours at short range. In Bengaluru the same change helps 1 h (−0.062) but hurts 6–12 h.
* LightGBM upwind PM2.5: −0.006 at 1 h (5/5 seeds); terrain gain share ≤ 2%. Terrain blend vs v3 blend: no improvement on 2024; on 2025 −0.5% at 1–6 h, worse at 12–24 h. **Final models unchanged.**
* Routing (Bengaluru, `bangalore/router/terrain_cost.py`): slope-aware speed (Tobler; cycling power balance) and ventilation (ACSM). On 300 trips the flat model under-counts dose by 12.0% (walking) and 13.7% (cycling) on average; terrain-aware routes save 0.9% / 4.9% of dose (max 5% / 17%).
Results: `results/protocol_v3/terrain_{validation,test}.md`, `bangalore/final_blr_results/terrain_v6/TERRAIN_RESULTS.md`, `bangalore/results/terrain_routing_effect.md`.

## Protocol v4 (journal study): ST-PIGNN v2 on an untouched 2026, both cities

### 2026-12-23 — Pre-registration, data and campaign
`docs/PROTOCOL_V4.md` (commits 2e32c1d, 8d177bf). London: train 2021–24, validation 2025, test 1 Jan – 31 Oct 2026 (R + P LAQN values, 46 network stations). Bengaluru (amendment 1): 2026 CPCB data pulled from OpenAQ v3 (`datetime_from`, current sensors), train to 2025-06-29, validation to 2026-03-28, test 1 Apr – 22 Dec 2026, run through the London code (`LONDON_PROTOCOL=v4_blr`). New models: ST-PIGNN v2 (`model/stpignn_v2.py`), DCRNN and Graph WaveNet (`model/st_baselines.py`). Long runs in tmux; several server restarts and two GPU out-of-memory crashes, all resumed from saved epochs. Test touched: no.

### 2026-12-24 06:30 — Round 1 validation (5-seed ensembles)
London: v2 1.971/2.528/3.142/3.677/4.319 against the blend 1.985/2.544/3.078/3.624/4.169. Bengaluru: v2 9.39 at 1 h against LightGBM 7.27; v2's validation error is lowest after epoch 1 and the epoch-10 rule kept overfit checkpoints. `results/protocol_v4*/v4_validation_round1.md`. Test touched: no.

### 2026-12-24 07:00 — Amendment 2: hybrid v2 on out-of-fold LightGBM (Tejas: "mix of 1 and 3")
Commit 3dcc4c4 before any new training: forecast = LightGBM + v2 correction, out-of-fold LightGBM on the training years (`model/lgbm_oof.py`), regularised, selection from epoch 1, longer-range inputs; controls: local-graph-only hybrid, attention hybrid. `model/hybrid.py`. Round 2 of 2.

### 2026-12-24 19:45 — Round 2 validation and freeze
Hybrid v2 on validation: London 2.058/2.601/3.115/3.647/4.195; Bengaluru 7.273/8.686/9.571/10.127/10.649, i.e. LightGBM plus about 1%. Tejas: "you have full control". Selection frozen in both cities, commit 8f34470 (primary candidate: hybrid v2; best baseline per horizon; 250 checkpoint hashes each).

### 2026-12-24 19:50 — 2026 scored once (`model/run_v4_test.sh`)
Test touched: **yes, once**. `results/protocol_v4/v4_test.md`, `results/protocol_v4_blr/v4_test.md`, summary `docs/PROTOCOL_V4_RESULTS.md`.
* **Primary (hybrid v2 vs best baseline):** London 0/5 (blend better at 1 and 3 h, ties at 6–24 h). Bengaluru 1/5 (24 h against the blend, −0.100), but a tie against LightGBM (−0.016).
* **Pre-registered (v2 alone vs best baseline):** 0/5 in both cities. London v2 ties the blend at 1–6 h (1.896 against 1.902 at 1 h), beats LightGBM at 1 h, beats DCRNN at 1–6 h and Graph WaveNet at 1–3 h. Bengaluru v2 overfits and loses to LightGBM, v1 and ridge everywhere.
* Hybrids beat DCRNN and Graph WaveNet at every horizon in both cities; hybrid controls equal the hybrid (no graph effect). Transport attention helps v2 alone only at 1 h in London.
**Reading:** the v3 ordering (blend ≥ LightGBM > neural) replicates on a second untouched year and in a second city. The paper is a controlled study: physics-informed and published spatio-temporal GNNs do not beat tuned gradient boosting on sparse urban PM2.5 networks.

### 2026-12-24 20:15–21:10 — Post-hoc Bengaluru v2 fix and journal paper update
After the 2026 scoring, Tejas asked to fix v2's Bengaluru overfitting and to write the journal paper with an "outperforms selectively" framing. Regularisation alone did little (3 h validation 11.15). A seed-11 validation ablation found the cause: the learned station embedding (1 h: 8.65 with it, 7.85 without; 3 h: 11.20 and 9.74). The fixed v2 (no embedding, 5 seeds, validation-chosen) scores 6.541/8.334/9.496/10.280/10.187 on 2026. This is post-hoc: it beats the frozen v2, DCRNN, Graph WaveNet and attention at most horizons, but still trails LightGBM everywhere. `results/protocol_v4_blr/v2fix_posthoc.md`. The paper (`paper/`, the 8 Dec Elsevier draft) is updated with protocol v4: every win and loss is named in Table 9 and in the text.

### 2026-12-24 21:55 – 2026-12-25 02:30 — Post-hoc departure-from-normal model (Tejas: "go")
Built `model/departure.py`: departure from the recent same-hour normal, a GRU over all inputs, and a wind-gated, advection-delayed upwind-departure term. Controls: no graph, shuffled wind, and LightGBM + the same departure features. Validation selection, 5 seeds, both cities; 2026 scored post-hoc. The graph term adds nothing (≤ 0.015 against both controls, both cities), so the stop rule fails. LightGBM + departure features beats LightGBM at every horizon in Bengaluru, on validation and on 2026 (−0.12 to −0.43, all significant, 5/5 seeds); in London only at 1 h (and at 3 h on 2026). `results/protocol_v4*/departure_*.md`, summary in `docs/PROTOCOL_V4_RESULTS.md`. Paper not changed.

### 2026-12-25 13:30–15:00 IST — Backcast confirmation of the departure features (Tejas: "go with a new untouched period")
Pre-registered in `docs/PROTOCOL_V4_BACKCAST.md` (commit 92aa49b) before any backcast value was used: frozen v4 LightGBM and LightGBM + departure boosters (hashes in `results/protocol_v4_backcast/frozen_models.json`), v4 training fit, v4 decision rule. Bengaluru 2019–2021 from the public OpenAQ archive (API key rejected, HTTP 401) and Open-Meteo; arrays `bangalore/final_blr_results/journal_v4/build_data_v4_backcast.py` and `model/convert_bengaluru_backcast.py` (`LONDON_PROTOCOL=v4_blr_bc`); rebuilt validation predictions equal v4's exactly. Scored once: LightGBM + departure beats LightGBM at all 5 horizons (−0.156/−0.362/−0.415/−0.580/−0.382, Holm p < 0.001, 5/5 seeds), and in every year. `results/protocol_v4_blr_bc/backcast.md`. London 2019–2020: amendment 1 (fresh LAQN pull, `pipeline/backcast_data.py`), ERA5 from CDS (`pipeline/era5_backcast.py`) pending.
