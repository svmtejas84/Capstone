# Protocol v4: ST-PIGNN v2 on an untouched 2026 test (journal study)

Fixed on 23 December 2026, before any v4 model was trained and before any 2026 concentration was read.
Every later change is appended under "Amendments" with its date and reason; nothing above that line changes.

## Goal

Tejas chose (23 Dec 2026) to aim the journal paper at a model result: an improved physics-informed graph model,
ST-PIGNN v2, that beats every strong baseline on data nobody has looked at. The claim is decided by the 2026
test, scored once. If ST-PIGNN v2 does not win, the paper reports that.

## Why a new protocol

* The 2025 London test (protocol v3) and the Bengaluru exploratory test have both been seen. A journal reviewer
  will ask for a period chosen in advance and scored once.
* Explainability showed why v1 could not win: its graph received raw metres, which swamped the messages
  between stations. ST-PIGNN v2 is designed around that finding (`london/model/stpignn_v2.py`).

## Data (London)

* **Dataset:** the v1-v3 cleaning with one change: provisional (P) LAQN values are accepted as well as ratified (R).
  LAQN ratifies with a lag of up to a year, so 2026 is about 92% provisional and 2025 about 34%. A deployed
  forecaster only ever sees provisional data, so this is also the realistic setting. Built by
  `london/pipeline/clean_rp.py` from the 6 December 2026 LAQN pull into `data/processed/cleaned/london_pm25_rp/`.
  The ratified-only dataset of protocols v1-v3 is untouched.
* **Periods:** train 2021-01-01 to 2024-12-31; validation 2025-01-01 to 2025-12-31; **test 2026-01-01 to
  2026-10-31** (ERA5 ends with October). There is a 24 h embargo before validation and before test.
* **Stations** (`model/select_network_v3.py` rules, coverage masks only): 46 network stations (at least 25% valid
  training hours; exact-coordinate aliases removed). 23 are scored on validation and 20 on test (at least 50%
  valid hours in that period).
* **Inputs:** as v3 (PM2.5, PM10 and NO2 as value/valid/age, causally lagged one hour; six ERA5 channels;
  elevation; calendar). ERA5 is reanalysis. The v3 forecast-weather test showed it costs at most about 1%;
  the same check is repeated on 2026 as a secondary analysis.

## Models

| Model | Role | Settings chosen on 2025 validation |
|---|---|---|
| **ST-PIGNN v2** | Candidate | Lookback {24, 48} × LR {3e-4, 1e-3} × penalty λ {0, 0.1}, per horizon, at seed 11; then 5 seeds |
| ST-PIGNN v1 + daily lag | The Bengaluru final model | LR per horizon (v1 rule); 5 seeds |
| Attention (GRU + all-station transformer) | Strong neural baseline | Lookback {24, 48} × LR {3e-4, 1e-3, 3e-3}; 5 seeds |
| LightGBM | Strong tabular baseline | Objective {l2, l1} × leaves {31, 127}; 5 seeds |
| LightGBM + attention blend | The v3 winner | Weight per horizon in steps of 0.1 |
| DCRNN, Graph WaveNet | Published spatio-temporal GNN baselines | Their published defaults, LR from {3e-4, 1e-3}; 5 seeds |
| Ridge, persistence, same-hour-yesterday | Simple baselines | Ridge alpha on validation |
| ST-PIGNN v2, local graph only | Control: does the all-station transport attention matter? | v2's chosen setting; 5 seeds |

All neural models use the v1 training loop: AdamW, batch 512, gradient clip 0.3, up to 30 epochs, patience 5,
best validation MAE from epoch 10. Seeds are 11, 23, 37, 51 and 79, and every reported model is the 5-seed mean.

### ST-PIGNN v2, in short

1. Each station's last 24 or 48 hours go through a shared GRU with a learned station embedding.
2. A local transport layer passes messages along the 4-nearest-neighbour graph. Each message carries distance
   (tens of km), the wind along the source-to-receiver direction, and the advection time.
3. Two attention layers let every station attend to every other station. A learned bias from the same transport
   features (plus crosswind) says how strongly the air at one station can reach another.
4. The head predicts the change from the last observed PM2.5 (persistence at initialisation). The optional
   wind-ordering penalty is the v1 physics term.
5. Extra causal inputs:
   * the daily lag
   * rolling 6, 24 and 168 h station means
   * the network mean
   * the station's training-period mean at the target hour of day

## Decision rules (fixed now)

* **Development** uses 2025 validation only. Any number of development rounds is allowed, and each is logged in
  `london/logs/EXPERIMENT_LOG.md`. The final configuration of every model is written to
  `results/protocol_v4/VALIDATION_SELECTION.json` and committed before 2026 is unlocked. Code refuses to read
  test batches until that file exists.
* **2026 is scored once.** No model, setting or blend weight changes after that.
* **Primary claim:** ST-PIGNN v2 beats the best baseline at a horizon when all three of these hold:
  * the paired 7-day block-bootstrap 95% CI of the MAE difference is below 0
  * the sign-flip p, Holm-corrected over the 5 horizons, is below 0.05
  * all 5 seeds beat the baseline ensemble
  
  The best baseline is the lowest validation MAE among all other models at that horizon. The paper's headline
  is the number of horizons won.
* **Secondary analyses:**
  * v2 against each baseline separately
  * the local-only control
  * 2026 with archived IFS forecasts in place of ERA5
  * results on ratified-only 2026 hours, where available
* **Bengaluru:** the same models and rules on Bengaluru, once April-December 2026 CPCB data has been pulled.
  Train runs to 2025-06-29. Validation is 2025-07-01 to 2026-03-28 (the old exposed test, now used only for
  selection). The test runs from 2026-04-01 to the end of the pulled data. These dates are added here as an
  amendment before any Bengaluru 2026 value is read.

## Amendments

**Amendment 1 (23 Dec 2026, before any Bengaluru 2026 value was read): Bengaluru data and layout.**
* The first 2026 pull failed: `pull_stations.py` sends `date_from`, which OpenAQ v3 ignores (the parameter is
  `datetime_from`), and several stored sensor ids stopped reporting in 2018-2022. `scripts/pull_stations_2026.py`
  now uses the current sensor of each location, the correct parameter and monthly requests. 12 stations have 2026
  PM2.5 in every month; 2026 weather comes from the Open-Meteo archive as before.
* Arrays: `bangalore/final_blr_results/journal_v4/build_data_v4.py` runs the V5 pipeline to 22 Dec 2026 (15 stations,
  as V5). On the shared training period, targets and features are identical to V5 (maximum difference 0.0).
  Splits: train 2022-01-01 to 2025-06-29, validation 2025-07-01 to 2026-03-28, **test 2026-04-01 to 2026-12-22**.
* `model/convert_bengaluru_v4.py` puts them in the London layout so every v4 model and script runs unchanged with
  `LONDON_PROTOCOL=v4_blr`. PM10 and NO2 have no observation mask in the Bengaluru arrays (train-filled), so their
  valid flag is 1 and age 0. Scoring follows the Bengaluru V5 rule: every station is an input and every observed
  station-hour is scored, because Bengaluru coverage is too sparse for London's 50% station rule.

**Amendment 2 (24 Dec 2026, after the first validation round, before any 2026 value was read in either city):
hybrid ST-PIGNN v2 on LightGBM.**

*Why.* On 2025 validation (5-seed ensembles), v2 led the best baseline (the LightGBM + attention blend) in London
by 0.014 and 0.016 µg/m³ at 1 and 3 h, and trailed it at 6, 12 and 24 h. In Bengaluru it trailed LightGBM at every
horizon (9.39 against 7.27 at 1 h). Its Bengaluru validation MAE is lowest after epoch 1 and rises after that, but
the inherited rule only selects from epoch 10, so the kept checkpoints were overfit. The full first-round table is in
`results/protocol_v4*/v4_validation_round1.md`.

*What is added (all choices on training and 2025 validation data only).*
* **Hybrid v2 (new primary candidate).** The forecast is LightGBM's forecast plus a correction from v2:
  z = z_LightGBM + g(x), where g is ST-PIGNN v2 with its zero-initialised head (so the untrained hybrid is exactly
  LightGBM). For the validation and test periods z_LightGBM is the frozen 5-seed LightGBM baseline ensemble. For
  the training years it is **out of fold**: each calendar year is forecast by LightGBM models fitted on the other
  training years, with 7 days purged on each side, the frozen LightGBM settings and each seed's frozen tree count,
  averaged over the 5 seeds (`model/lgbm_oof.py`). No LightGBM model ever forecasts hours it was trained on.
* **Regularisation and selection.** The hybrids use dropout 0.2 and weight decay 0.05, no wind penalty, and select
  the best validation epoch from epoch 1 (the epoch-10 rule existed for the penalty warm-up).
* **Longer-range inputs**, both cities: PM2.5 at the target hour one week earlier (with a valid flag) and the 72 h
  station mean, both causal.
* **Grid** at seed 11, lookback 24: LR {1e-4, 3e-4} × hidden size {32, 64}, per horizon. Then 5 seeds.
* **Controls**, same chosen settings and 5 seeds: the hybrid with the local-graph-only v2, and the hybrid with the
  attention model in place of v2 (does the transport graph matter beyond a generic neural correction?).

*Claims.*
* **Primary (amended):** hybrid v2 against the best baseline per horizon, with the rule above. The baseline set is
  unchanged: v1 + daily lag, attention, LightGBM, the LightGBM + attention blend, DCRNN, Graph WaveNet and ridge.
* **Still reported, as pre-registered:** v2 alone against the best baseline, and every v1-protocol secondary.
* **Secondary:** hybrid v2 against each hybrid control and against each baseline.
* This is development round 2 of 2. After it, every selection is frozen and 2026 is scored once.

## Result (24 Dec 2026)

Selection frozen in commit 8f34470, then 2026 was scored once in both cities. The primary claim fails: 0/5 horizons
in London, and 1/5 in Bengaluru (24 h, against the blend; a tie against LightGBM). The pre-registered v2-alone claim
also fails (0/5 in both cities). See `docs/PROTOCOL_V4_RESULTS.md`.
