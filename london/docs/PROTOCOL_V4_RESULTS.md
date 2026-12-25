# Protocol v4 results: the untouched 2026 test, scored once

Pre-registration: `docs/PROTOCOL_V4.md` (amendments 1 and 2). Selection frozen in commit 8f34470 before any 2026 value
was read, in both cities. Full tables: `results/protocol_v4/v4_test.md` (London) and
`results/protocol_v4_blr/v4_test.md` (Bengaluru); validation rounds in `v4_validation_round1.md` and `v4_validation.md`.

* **London:** 46 network stations, 20 scored, 1 Jan – 31 Oct 2026 (ratified and provisional LAQN data, ERA5 weather).
* **Bengaluru:** 15 stations, every observed station-hour scored, 1 Apr – 22 Dec 2026.
* Every number is the MAE (µg/m³) of a 5-seed ensemble, on the station-hours that every model scores (121,618 per
  horizon in London, 42,901 in Bengaluru).
* **Win rule:** A beats B at a horizon when all three hold: the 7-day block-bootstrap 95% CI of the difference is
  below 0, the Holm-corrected sign-flip p is below 0.05, and all 5 seeds of A beat the B ensemble.

## Headline

**The primary claim fails.** The hybrid ST-PIGNN v2 does not beat the best baseline in London at any horizon. In
Bengaluru it wins at 24 h only, and that one win comes from the comparator, not from the model:
* On validation, the LightGBM + attention blend was the best baseline at 24 h, so it became the comparator.
* In 2026 that blend did worse than LightGBM alone.
* Against LightGBM, the hybrid's 24 h difference is −0.016 µg/m³, which is inconclusive.

**The pre-registered claim (v2 alone) also fails:** 0 of 5 horizons in either city.

**What the study does show is a robust ordering:**
1. In both cities, gradient-boosted trees are the model to beat.
2. A neural correction on top of LightGBM changes its error by about 1% at most.
3. The published spatio-temporal GNNs (DCRNN, Graph WaveNet) lose clearly to LightGBM and to the hybrids at every
   horizon.
4. In London, ST-PIGNN v2 is the strongest standalone neural model at short horizons. It ties the best blend at 1 to
   6 h and beats LightGBM alone at 1 h.

## London, 2026

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| Hybrid ST-PIGNN v2 (primary) | 1.961 | 2.470 | 2.865 | 3.277 | 3.693 |
| ST-PIGNN v2 alone | **1.896** | 2.427 | 2.879 | 3.435 | 3.808 |
| LightGBM + attention blend (best baseline at every horizon) | 1.902 | **2.414** | 2.856 | 3.289 | **3.668** |
| LightGBM | 1.972 | 2.481 | 2.877 | 3.294 | 3.670 |
| Attention | 1.914 | 2.439 | 2.943 | 3.399 | 3.814 |
| ST-PIGNN v1 + daily lag (previous final model) | 2.106 | 2.612 | 3.001 | 3.443 | 3.819 |
| Graph WaveNet | 1.992 | 2.542 | 2.977 | 3.512 | 3.864 |
| DCRNN | 2.067 | 2.597 | 3.028 | 3.497 | 3.893 |
| Ridge | 2.633 | 3.010 | 3.642 | 3.767 | 3.892 |

The hybrid controls are within 0.013 of the hybrid at every horizon (local-graph-only hybrid 1.967 / 2.464 / 2.864 /
3.279 / 3.680; attention hybrid 1.968 / 2.463 / 2.858 / 3.289 / 3.686). No baseline has the lowest value at 6 or
12 h: at 6 h it is the local-graph-only v2 (2.847), and at 12 h the hybrid v2 (3.277). Both margins are within noise.

| Comparison | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| Hybrid v2 vs blend (**primary**) | blend better (+0.058) | blend better (+0.055) | tie (+0.009) | tie (−0.012) | tie (+0.024) |
| v2 alone vs blend (pre-registered) | tie (−0.007) | tie (+0.013) | tie (+0.023) | blend better (+0.147) | blend better (+0.140) |
| v2 alone vs LightGBM | **v2 better (−0.076)** | tie (−0.054) | tie | LightGBM better | LightGBM better |
| v2 alone vs DCRNN | **v2 better** | **v2 better** | **v2 better** | tie | tie |
| v2 alone vs Graph WaveNet | **v2 better** | **v2 better** | tie | tie | tie |
| v2 alone vs v1 + daily lag | **v2 better (−0.211)** | **v2 better** | **v2 better** | tie | tie |
| v2 vs local-graph-only v2 | **v2 better (−0.066)** | tie | tie | tie | tie |
| Hybrid v2 vs DCRNN, Graph WaveNet, v1, ridge | **hybrid better at every horizon** | | | | |

## Bengaluru, 2026

| Model | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| Hybrid ST-PIGNN v2 (primary) | 6.175 | 7.454 | **8.210** | **8.887** | 9.552 |
| LightGBM (best baseline 1–12 h) | **6.174** | 7.454 | 8.215 | 8.890 | 9.568 |
| LightGBM + attention blend (best baseline 24 h) | 6.174 | 7.454 | 8.215 | 8.890 | 9.652 |
| ST-PIGNN v1 + daily lag | 6.653 | 8.235 | 9.193 | 9.752 | **9.491** |
| Ridge | 7.127 | 9.011 | 10.028 | 10.131 | 9.564 |
| Graph WaveNet | 6.967 | 9.298 | 10.264 | 11.510 | 11.611 |
| DCRNN | 7.063 | 9.286 | 10.234 | 10.979 | 10.145 |
| Attention | 7.321 | 9.097 | 10.792 | 10.944 | 12.105 |
| ST-PIGNN v2 alone | 8.311 | 9.282 | 10.696 | 11.480 | 11.995 |

* **Primary:** ties at 1 to 12 h (differences of 0.005 or less). At 24 h the hybrid beats the blend (−0.100), but it
  ties LightGBM.
* The hybrid beats DCRNN, Graph WaveNet and attention at every horizon, and v1 and ridge at 1 to 12 h.
* **v2 alone overfits Bengaluru's 15 stations.** It loses to LightGBM, the blend, v1 and ridge at every horizon, and
  at best ties the other neural baselines. This matches the validation diagnosis: the best epoch is the first.

## What this means for the paper

1. **Honest framing: a controlled study, not a new state of the art.** Two pre-registered rounds, one held-out year
   per city, and a single scoring: on sparse urban PM2.5 networks, physics-informed graph models do not beat a
   well-tuned gradient-boosted model. This held in 2025 (protocol v3) and again in 2026, in both cities.
2. **A positive result that holds:** published spatio-temporal GNNs (DCRNN, Graph WaveNet) lose to LightGBM in both
   cities. ST-PIGNN v2 beats them in London at short horizons, and the hybrid beats them everywhere. A paper that only
   compared GNNs with one another would have reached the opposite conclusion.
3. **The transport-biased attention helps only at 1 h in London** (v2 against its local-only control). The hybrid
   controls show no graph effect, so there is no general evidence that the transport graph matters.
4. **The 2025 → 2026 replication** is itself a contribution: the v3 ordering (blend > LightGBM > neural) reappears on
   a year that nobody touched.

## Remaining limitations to state

* London's 2026 data includes provisional (not yet ratified) LAQN values. Bengaluru's 2026 data is OpenAQ's copy of
  CPCB data.
* ERA5 weather is reanalysis. Operational use would rely on forecasts: the v3 IFS test showed a loss of at most about
  1%, but it was not repeated for 2026.
* The test period covers 10 months in London and 9 in Bengaluru, not a full year.
* Point forecasts only. Prediction intervals (for example, conformal) were not part of protocol v4.

## Post-hoc: fixing v2's overfitting in Bengaluru (after the 2026 scoring)

These models were designed and tuned on validation after the single 2026 scoring, so their 2026 numbers are post-hoc and
do not change the result above. Code: `model/blr_regularised.py` and `model/blr_regularised_score.py`; tables in
`results/protocol_v4_blr/v2fix_posthoc.md`.

* **Regularisation alone does little.** With a smaller model, dropout {0.2, 0.4}, weight decay 0.05, input noise and
  selection from epoch 1, v2 still reached only 11.15 at 3 h on validation, against 8.69 for LightGBM.
* **Cause found by a validation ablation at seed 11:** the learned station embedding. It memorises each station's
  level, and that level shifts between the training and validation periods. Validation MAE:

  | v2, seed 11 | 1 h | 3 h |
  |---|---|---|
  | With the embedding | 8.65 | 11.20 |
  | Without it | 7.85 | 9.74 |

  Removing the attention, the extra inputs or half the lookback changed little.
* **Fixed v2** (no station embedding; hidden size and LR chosen on validation; 5 seeds), 2026 MAE:
  6.541 / 8.334 / 9.496 / 10.280 / 10.187 at 1 / 3 / 6 / 12 / 24 h.
  * **Better than the frozen v2** by 0.95 to 1.81. Under the full rule this holds at 1, 3, 6 and 24 h; at 12 h only
    4 of 5 seeds are better.
  * **Beats:** DCRNN at 1–6 h, Graph WaveNet and attention at 1–6 h and 24 h, ridge at 1–3 h.
  * **Still trails:** LightGBM and the blend at every horizon, and v1 + daily lag at 6–24 h.

## Journal paper

The 8 Dec Elsevier draft (Environmental Modelling & Software) now lives in `paper/`, updated with protocol v4:
* the v2, hybrid and DCRNN / Graph WaveNet methods, and the v4 protocol;
* the 2026 tables and a wins/losses table;
* the "outperforms selectively" framing, which names every win and every loss;
* the post-hoc Bengaluru fix;
* a new title, abstract, highlights, discussion and conclusions.

Build: `tectonic -X compile paper/main.tex`.

## Post-hoc: departure-from-normal model (both cities)

Run after the 2026 scoring, at Tejas's request. The model forecasts each station's departure from its recent normal
instead of the raw level:

* the recent normal is the same hour of day over the last 7 days, scaled by the last 7 days' spread;
* the own-history term is a GRU over every input we have;
* a wind-gated term carries the departures of upwind stations, delayed by the advection time.

Code: `model/departure.py`. Controls:
* the same model with no graph;
* the same model with wind shuffled within each month;
* LightGBM given the same departure features (`model/lgbm_departure.py`).

All settings were chosen on validation, and every model is a 5-seed ensemble. Tables:
`results/protocol_v4*/departure_{validation,test}.md`.

**The graph term adds nothing in either city.** Removing it, or replacing the wind with shuffled wind, changes MAE by
at most 0.015 on validation and on 2026. The stop rule agreed with Tejas (the real graph must beat these controls)
therefore fails, and the departure model is not a graph-model result.

| MAE (µg/m³) | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| London validation: departure model | 2.065 | 2.612 | 3.163 | 3.720 | 4.300 |
| London validation: v2 | 1.971 | 2.528 | 3.142 | 3.677 | 4.319 |
| Bengaluru validation: departure model | 7.516 | 9.097 | 9.866 | 10.658 | 10.585 |
| Bengaluru validation: fixed v2 (no embedding) | 7.684 | 9.557 | 10.806 | 11.698 | 10.945 |
| Bengaluru 2026 (post-hoc): departure model | 6.357 | 7.792 | 8.758 | 9.816 | 9.674 |
| Bengaluru 2026 (post-hoc): LightGBM | 6.174 | 7.454 | 8.215 | 8.890 | 9.568 |

* **London:** the departure model loses to v2 at 1 and 3 h on validation.
* **Bengaluru:** it is the best neural model, but it still trails LightGBM at 1–12 h on validation and on 2026.

**The departure features improve LightGBM**, measured as LightGBM + departure features minus LightGBM, 5-seed
ensembles, under the full rule:

| | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| Bengaluru validation | −0.125 ✓ | −0.244 ✓ | −0.307 ✓ | −0.243 ✓ | −0.270 ✓ |
| Bengaluru 2026 (post-hoc) | −0.120 ✓ | −0.276 ✓ | −0.363 ✓ | −0.428 ✓ | −0.286 ✓ |
| London validation | −0.010 ✓ | −0.009 | −0.005 | +0.000 | −0.023 |
| London 2026 (post-hoc) | −0.014 ✓ | −0.019 ✓ | −0.021 | −0.027 | −0.023 |

✓ = CI below 0, Holm p < 0.05 and 5/5 seeds better.

In sparse Bengaluru, giving LightGBM each station's recent normal, spread and the delayed upwind departures cuts its
error by 2–5% at every horizon, on validation and again on 2026. Bengaluru 2026 MAE becomes 6.054 / 7.178 / 7.852 /
8.463 / 9.281, the best of any model there. The 2026 numbers are post-hoc, so this needs a new untouched period
before it can be claimed as confirmed.

## Confirmation on untouched years: the backcast (pre-registered, scored once)

Tejas asked for a result that is not post-hoc. No period after 22 Dec 2026 exists yet, so the untouched data are the
years before training: Bengaluru 2019–2021 and London 2019–2020. `docs/PROTOCOL_V4_BACKCAST.md` fixed the test
(commit 92aa49b) before any of those values was used. Both models are the frozen protocol v4 boosters (hashes
recorded, no retraining), and every scaling statistic is the v4 training fit. Rebuilt validation predictions
reproduce v4 exactly.

**Bengaluru 2019-01-15 to 2021-12-30** (8 stations reporting, 79,326 station-hours per horizon;
`results/protocol_v4_blr_bc/backcast.md`):

| | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|
| Persistence | 9.299 | 12.001 | 13.469 | 13.349 | 13.001 |
| LightGBM | 8.002 | 9.471 | 10.285 | 10.830 | 11.727 |
| LightGBM + departure features | 7.846 | 9.109 | 9.870 | 10.251 | 11.346 |
| Difference | −0.156 ✓ | −0.362 ✓ | −0.415 ✓ | −0.580 ✓ | −0.382 ✓ |

All five horizons pass the full rule (Holm p < 0.001, 5/5 seeds), and the gain holds in each year separately,
2020 included. **The Bengaluru claim is confirmed:** the departure features improve LightGBM by 2–5% at every
horizon on three untouched years. Caveats: this is a backcast (earlier than training, not later), only 8 of the 15
stations existed then, and the station data come from the public OpenAQ archive (the API key was rejected on
25 Dec 2026); the archive matches the API on 96.7% of the rows both hold.
