# London protocol v1 — decisions (2026-12-06)

**Authority.** The "supervisor review" gate named in earlier London documents was an earlier AI session that no longer exists. On 2026-12-06 Tejas asked Claude to make these calls and proceed. Each decision below closes one item of `UNRESOLVED_L1B_DECISIONS.md` and gives the reason. Everything here was decided **before any London model fit and without looking at any London concentration outcome**. Only coverage masks, metadata and the source relations already documented were used.

**Goal.** Replicate Bengaluru V5 (`bangalore/final_blr_results/controlled_validation_v5/`) on an independent city, with one improvement Bengaluru could not have: a test year that is touched **once**, after validation-only selection is committed.

## Research questions (same as Bengaluru V5)

- **RQ1 Graph topology:** does the station graph beat a self-loop graph and a degree-preserving rewired graph?
- **RQ2 Daily lag:** does the causal same-hour-yesterday input improve the model, and does the model beat simple temporal baselines?
- **RQ3 Wind penalty:** does an actual-wind penalty beat fairly selected false-wind, Laplacian and zero alternatives?

Secondary analyses (unseen-location test, station-density curve) are deferred to protocol v2 and do not touch the v1 test year.

## Decisions

| # | Item | Decision | Reason |
|---|---|---|---|
| 1 | Measurement standard and network | **21 stations**: every LAQN code with at least 50% valid PM2.5 hours in each of train, validation and test. The codes are BQ7, BX2, BY7, CE2, CR8, GB0, GN3, GN6, GR9, HP1, LW2, LW5, SK6, SK8, SK9, SKA, SKB, SKC, TH4, TL6, WMD (`results/protocol_v1/network.csv`). 19 of the earlier 25 stay. CW3, GN0, LB4, NM2, NM3 and ST5 drop out (below 50% in at least one period), and GN6 and TL6 join. Tier B/C labels are not used to exclude stations. | The UK requires all LAQN PM2.5 instruments to be reference or equivalent once corrected. Tier C only meant that local documentation was missing. Coverage in every period keeps the test population comparable to training. No duplicate coordinates remain. |
| 2 | QA and signed values | **Ratified (R) only.** Negative values stay as published (flagged). | 2021–2024 is almost fully ratified, so R-only costs very little. Small negatives are instrument noise around zero, and removing them would bias low concentrations upward. |
| 3 | Physical identities | Exact-coordinate aliases are never both in the network. None of the 21 share coordinates. | Avoids counting one site twice. |
| 4 | Pollutant channels | **PM2.5 (target), PM10 and NO2** as inputs, each with value, valid-mask and age channels. Missing channels are zero plus mask, not imputed. | These are the three species with broad co-location. SO2 and CO are almost absent, and FINE/PM1/TSP are not reference measurements. |
| 5 | FINE gap fill | BQ7 and BX2 use ratified FINE ÷ 1.06 where PM25m is missing (only in 2021 to April 2022). The source is recorded per hour. | PM25m = FINE ÷ 1.06 exactly on every overlap hour (UK Fidas 200 correction). |
| 6 | Architecture interface | Same GINEConv–GRU backbone. Only the first layer widens to the London channel count. Same 12-hour lookback. | Smallest change that keeps the replication faithful. |
| 7 | Weather | **ERA5 single levels, retrospective, valid-time aligned, bilinear to each station** (u10, v10, t2m, RH, surface pressure, 1-hour precipitation). The wind field for graph penalties uses per-station ERA5 u/v. | 100% complete, physically consistent, and per-station (Bengaluru used one station's wind for all). Being retrospective means "with perfect weather" and is stated as such. It matches the Bengaluru archive-weather setup. |
| 8 | DSM | Static surface elevation is an input channel (constant per station). | Cheap, complete (21/21), and it can only help the graph distinguish sites. |
| 9 | Chronology | **Train 2021-01-01 to 2022-12-31; validate 2023; test 2024** (UTC). A 24-hour embargo at each boundary. Inputs may reach back across a boundary (carry-in), but targets never do. | Each period has full seasonal cycles, the data is fully ratified, and the test year has never been examined for outcomes. |
| 10 | Issue-time rule | Same as Bengaluru V5: issue c = T − h, and pollutant inputs come from hours ≤ c − 1. Horizons are 1, 3, 6, 12 and 24 h. | Exact replication of the causal rule. |
| 11 | Graph and controls | UTM 30N coordinates. Directed 4-NN for the original graph (as Bengaluru). Controls are 21 self-loops and one frozen degree-preserving rewiring (seed 2026). | Same as Bengaluru V5 RQ1. If any node gets no incoming arc it is reported, not fixed, to keep parity. |
| 12 | Wind penalty grid | Same 18-strength grid and families as V5 (actual, within-month shuffle, full shuffle, reverse, constant north, Laplacian, zero). λ is selected per family on validation only. | Same as Bengaluru V5 RQ3. |
| 13 | Baselines and statistics | Persistence, same-hour-yesterday, and the V5 temporal baselines. **MAE** on the common observed-target mask. **Five seeds** (11, 23, 37, 51, 79, the Bengaluru seeds). 2,000 seven-day moving-block bootstrap resamples for CIs, sign-flip tests over seven-day blocks, and Holm correction within each RQ family. | Same as Bengaluru V5. |
| 14 | Compute and failure policy | Run on the shared V100 only when the other user's job leaves room. Fits that fail or hit the epoch cap are kept and reported. Test predictions are generated only after `VALIDATION_SELECTION.json` is committed and pushed. | Avoids hidden selection. |
| 15 | LAQN rights | Educational/research use. Raw LAQN data stays out of git and out of any public artifact. Only aggregates and model outputs are shared. | LAQN API terms clause 9. |

## Test-set rule

The 2024 test year is used only (a) as a coverage mask for decision 1 (already done) and (b) once, for final scoring after validation selection is committed. Any change to this protocol after test scoring is an amendment and must be labelled as post-test.

## Verdict rule: "does the Bengaluru model work with rich data?" (fixed 2026-12-06, before any London model result was examined)

This was added after only validation MAEs for the simple baselines and the first learning-rate epochs were visible. No neural model comparison and no test-year value had been seen.

* **Model:** the Bengaluru GINEConv-GRU on the original graph, no penalty, at the validation-selected learning rate. **Ensemble** = mean prediction of the 5 seeds.
* **Comparator:** the **best simple baseline per horizon, chosen on 2023 validation** from persistence, same-hour-yesterday, climatology, station train mean and ridge. Choosing on validation, not test, stops the comparator being cherry-picked.
* **Test:** 2024, scored once, on the common scored pairs. The statistic is the paired difference in MAE (model minus baseline), with a 95% CI from 2,000 seven-day moving-block bootstrap resamples. Holm correction is applied across the 5 horizons.
* **"Works"** = the CI is entirely below 0 at a horizon, with 5/5 seeds individually better. **"Does not beat simple baselines"** = the CI is entirely above 0. Anything else is **inconclusive** at that horizon. The overall verdict is reported per horizon. It is not averaged into one number.
* RQ1–RQ3 (graph, daily lag, wind penalty) are answered with the same CI rule, inside their own Holm families, exactly as in Bengaluru V5.
* Stronger candidate architectures may be added to the scored list only if they are committed in `VALIDATION_SELECTION.json` before the test is unlocked. They do not change this verdict.
