# London one-command data update

```sh
cd ~/Capstone
london/update.sh              # pull everything new, then rebuild the cleaned dataset
london/update.sh --watch      # same, and keep polling ERA5 every 5 min until all published months are in
london/update.sh --status     # what's saved, open and queued (no network)
```

Ctrl-C at any point is safe. Every unit of work is checkpointed in `london/data/pipeline/state.json`, so rerunning the command continues from where it stopped. Only one update can run at a time (lock file).

## What a run does

1. **LAQN pollutants** (`pipeline/laqn.py`). Pulls one CSV per station-year for the 25 stations and the species in `config.json`, from `start_year` up to the last full hour. A station-year becomes **final** once the year is over and every value is ratified (R). Final years are never fetched again. Open years (the current year, or any year with provisional values) are re-fetched on every run, because LAQN ratifies data months after it publishes it. Each fetch is a new dated file under `data/raw/laqn_pipeline/<station>/`, and the newest one is used.
2. **ERA5 weather** (`pipeline/era5.py`). Finds every published month (month end + 6 days) without processed weather. Submits one CDS job per year (one job for a full past year), saves the job ID straight away, and on later runs polls that same job. Finished results are downloaded immediately (CDS deletes them after a few days), validated, and processed into the same monthly files D4 uses. If results expire before download, the months are requested again on the next run. At most 3 jobs are open at once.
3. **Cleaning** (`pipeline/clean.py`). Builds `data/processed/cleaned/london_pm25/year=YYYY/london_pm25_clean_YYYY.parquet`, plus `manifest.json` and `results/pipeline/cleaning_report.csv`. It only rebuilds when an input or the config changed (`--rebuild` forces it).

## Cleaning rules (edit `config.json`)

All rules are **candidates pending supervisor review** (`docs/UNRESOLVED_L1B_DECISIONS.md`). Raw values always stay in the output next to the cleaned ones.

| Setting | Default | Effect |
|---|---|---|
| `accepted_qa` | `["R"]` | Only ratified values count as valid. Add `"P"` to accept provisional values. |
| `negative_policy` | `flag` | `flag` keeps negatives and marks them. `mask` makes them invalid. `zero` sets them to 0. |
| `max_plausible_ug_m3` | 1000 | Values above this are marked implausible and invalid. |
| `age_cap_hours` | 168 | Caps the "hours since last valid value" feature at one week. |
| `fidas_fine_fill` | BQ7, BX2, ÷1.06 | Where official PM2.5 is missing, uses ratified uncorrected Fidas PM2.5 ÷ 1.06 (UK Fidas 200 correction), and marks the source. |

Output columns per pollutant: `_raw`, `_qa`, `_negative`, `_implausible`, `_valid`, `_clean`, `_age_h`. Target: `pm25_target`, `pm25_target_valid`, `pm25_target_source`, `pm25_target_age_h`. Weather comes from ERA5 (`cds_era5_*`, `era5_available`), and static columns are coordinates, site type and DSM elevation. No splits, scaling or target imputation happen here.

Tests: `PYTHONPATH=london/.deps:london/pipeline:london/scripts python -m pytest -q london/tests/test_pipeline.py`
