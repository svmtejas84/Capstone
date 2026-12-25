# Protocol v4 backcast: confirming the departure features on years nobody has used

Fixed on 25 December 2026, before any backcast-period concentration was read into a model, a feature or a score.
Only coverage counts (how many readings each station has) were looked at. Every later change is appended under
"Amendments" with its date and reason; nothing above that line changes.

## Why

The departure-from-normal features (`london/model/lgbm_departure.py`) were designed after the 2026 test had been
scored once (protocol v4). Their 2026 numbers are therefore post-hoc. Tejas asked (25 Dec 2026) for a confirmation
that is not post-hoc. No period after 22 December 2026 exists yet, and 2022-2026 (Bengaluru) and 2021-2026
(London) have all been used, so the untouched data are the years before training:

* **Bengaluru 2019-2021.** No earlier round read any Bengaluru value before 2022 (every config starts training on
  2022-01-01; no pre-2022 file was on disk before today).
* **London 2019-2020.** The LAQN archive for these years was downloaded in the historical acquisition and only
  counted (coverage tables in `results/historical_acquisition/`). No model, fit or score has used a value.

This is a backcast: the models forecast hours that lie before their training data. It tests whether the gain
carries over to a period the models and their designer never saw, not whether it holds in the future.

## Frozen models (no retraining, no tuning)

Both arms are the 5-seed boosters exactly as saved by protocol v4 and the departure round (commit 64e7568), with
their tree counts. Per-file SHA-256 is in `results/protocol_v4_backcast/frozen_models.json`, written with this file.

* **A: LightGBM + departure features** (`data/processed/model/protocol_<city>/lgbm_departure/h*_seed*.txt`)
* **B: LightGBM** (`data/processed/model/protocol_<city>/lgbm/h*_seed*.txt`), the protocol v4 baseline

Persistence is reported as a reference.

## Data

Every statistic that the pipeline fits (scaling, fill medians, PM2.5 imputation tables and ratios, target
transform, station climatology) is taken from the existing training fit, unchanged. The backcast rows are built
with the same code and rules as the protocol v4 rows; the 2022+ (Bengaluru) and 2021+ (London) rows of the arrays
stay byte-identical to the protocol v4 arrays.

**Bengaluru.** Station data from the public OpenAQ archive (`bangalore/scripts/pull_stations_backcast.py`), because
the project API key was rejected on 25 Dec 2026. The archive and the API hold the same measurements with the
archive timestamp 15 minutes later; on the January 2022 rows both hold, 96.7% of values are identical. Eight of the
15 network stations report before 2022 (5547, 5548, 5607, 6973, 6974, 6975, 6983, 6984); the other seven are inputs
filled by the usual rules and are never scored. Weather: Open-Meteo, the same request as `scripts/pull_weather.py`.
Scoring: the Bengaluru v4 test rule (every observed station-hour).

**London.** LAQN archive values (same cleaning as `pipeline/clean_rp.py`, R and P accepted) and ERA5 from CDS with
the same request as `pipeline/era5.py` (`pipeline/era5_backcast.py`). Inputs: the 46 protocol v4 network stations.
Scored stations: network stations with at least 50% valid hours in the backcast period (the v4 test rule, from
coverage masks only). London runs only if the ERA5 jobs finish; it is a secondary analysis.

**Periods.** Bengaluru: scored 2019-01-15 to 2021-12-30 (arrays start 2019-01-01, so the 168 h inputs and the
7-day normal have two weeks of history). London: scored 2019-01-15 to 2020-12-30. The usual 24 h embargo at the
start of the scored period applies.

## Decision rule (fixed now)

* **Primary (Bengaluru):** A beats B at a horizon when all three v4 conditions hold: the paired 7-day
  block-bootstrap 95% CI of the MAE difference (A − B) is below 0; the sign-flip p, Holm-corrected over the 5
  horizons, is below 0.05; and all 5 seeds of A beat B's 5-seed ensemble.
* The claim "the departure features improve LightGBM at every horizon" is **confirmed** only if A beats B at all
  5 horizons; otherwise the paper states the horizons where it holds and where it does not.
* **Secondary:** London with the same rule; each backcast year separately (2020 includes the COVID-19 lockdown),
  reported descriptively without a test.
* Scored once. Nothing about A or B changes afterwards.

## Amendments

**1 (25 Dec 2026, before any London backcast value was used): London station data from a fresh LAQN pull.** The
historical archive turned out to lack PM2.5 at several network stations (for example BL0 and BQ7; found from
coverage counts). The London backcast therefore uses the pipeline's own LAQN fetch (`pipeline/laqn.py`, the source
of the 2021+ data), for 2019 and 2020 and the 46 network stations (`pipeline/backcast_data.py`), with the v4
cleaning (R and P accepted). Arrays: `model/build_arrays_backcast.py`, scaled with the v4 training statistics.

**Result (Bengaluru, scored once on 25 Dec 2026):** A beats B at all 5 horizons
(`results/protocol_v4_blr_bc/backcast.md`). The claim is confirmed for Bengaluru.
