# ST-PIGNN-London-Full — Phase D1–D3 environmental data engineering

**Verdict: bounded retrospective integration built; strict operational dataset BLOCKED.** This phase acquired a limited London weather archive, migrated existing data to the supervisor's required directories, standardized the acquired air-quality records, built a source-labelled 2021–2024 retrospective station-hour view, and audited its hashes, masks and coverage. It did **not** train, fit, tune or evaluate a forecasting model, choose test periods or finalize station holdouts.

## Recovery and storage

Work began on branch `research/controlled-validation-v5` at commit `7181c2eda5e5626c753eb9485f37a567620ad966`; the London subtree was clean, and unrelated untracked Bengaluru work was left untouched. Starting capacity was approximately 91 GiB free disk and 121 GiB available memory. The previously acquired 2016–2025 LAQN archive, separate partial-2026 archive and Copernicus DSM were reused; no pollutant or DEM source was redownloaded.

All raw files now physically reside under `london/data/raw/`; all analytical copies and the DSM clip reside under `london/data/processed/`. The verified migration covered old LAQN API/CSV/quality records, source documents, observed-only Parquet and the DSM clip. Relative compatibility links preserve immutable historical-manifest paths. `migration_record.csv` records original and physical paths, file counts, bytes and tree SHA-256. New code uses the physical paths. The original source manifests and prior gate reports were not rewritten. Full post-migration SHA verification reports **6,262 historical/preserved files OK** and **5,148 D1–D3 files OK**, with no mismatches; see `source_hash_verification.json`. One preserved legacy sample outside the accepted acquisition manifests is hashed in `legacy_unmanifested_source.csv` and excluded from counts.

`raw_data_manifest.csv` and `processed_data_manifest.csv` are compact dataset-level registers. Their referenced per-file manifests contain exact relative paths, URLs where applicable, SHA-256, bytes, status and filtering rules. Raw and processed datasets are excluded from Git.

## D1 — acquired meteorology

The LAQN archived hourly source was screened at 30 weather-form sites. A 2021–2024 core plus 12 quarterly gap-fill requests yielded **539,857 numeric station-weather hours** at 16 source site codes, across seven source codes: wind speed/direction, temperature, relative humidity, pressure, rainfall and solar radiation. All numeric weather readings in these current exports carry P. Three annual requests failed by connection reset; their exact years were replaced by complete, hashed quarterly source requests. Failed requests remain visible in the annual manifest. Source values, units and P labels were retained. These are **retrospective final-archive observations** without verified historical publication times.

A bounded Open-Meteo ERA5-Land point-extract attempt saved seven 2021 files before HTTP 429. It covers **35 of 148 requested metadata coordinates** in 2021 only, with **306,600 coordinate-hours** each for temperature, relative humidity and dew point. Five additional requested fields—precipitation, pressure, wind speed/direction and gust—returned only nulls. This is consistent with the [provider's ERA5-Land variable matrix](https://open-meteo.com/en/docs/historical-weather-api). The remaining 113 of 120 planned batches were not acquired, and no rate-limit workaround was attempted. The source is retrospective reanalysis, not an operational forecast. UKV, ECMWF operational forecasts and MIDAS were not downloaded because credentials/access, archive size, release-time proof and licence terms are still unresolved. See [acquisition detail](meteorology_acquisition_report.md) and `meteorology_coverage.csv`.

## D2 — standardized and integrated data

`london/data/processed/air_quality/standardized/` holds **35,240,507** observed numeric LAQN rows: 33,310,678 in the complete 2016–2025 archive plus 1,929,829 in separate partial 2026. All 12 numeric pollutant source codes remain separate. Every row retains source station code, provisional coordinate ID, UTC interval, original numeric/text value and unit, R/P status, instrument evidence tier, source request/file/hash and retrospective information class. Physical-location ID, first-publication time and unapproved harmonized-unit fields remain null. **156,048 negative readings were preserved.** No target was imputed or clipped.

`london/data/processed/meteorology/` has source-specific Parquet for LAQN weather and the partial ERA5-Land extract; issue/publication times are not fabricated. `london/data/processed/static/` has the Copernicus GLO-30 Public 2021 **digital surface model** clip and **254/254** valid station-coordinate elevation samples (EPSG:4326 horizontal, EGM2008 heights). This is surface height, not bare-earth terrain or a demonstrated predictor.

`london/data/processed/integrated/retrospective_station_hour/year=YYYY/` contains four source-labelled station-hour partitions, **5,540,112 rows** over 158 LAQN site codes and every UTC hour of 2021–2024. Twelve pollutant value/mask/QA/unit groups, seven LAQN weather groups, partial ERA5-Land fields, coordinates, site type, tier, DSM height and information class are retained. Sparse channels remain null; PM25 hours are not removed for missing secondary pollutants. The version manifest is `london/data/processed/candidate_datasets/London-Retrospective/manifest.json`. The view is **partial-weather and not model-ready**: site codes are not certified independent physical locations; QA, unit and information policies remain open. Operational and latency-simulated candidate datasets were not created.

## D3 — availability and integrity

| Year | All-pollutant site codes observed | PM25m site codes observed | PM25m observed hours | PM25m R hours | LAQN WSPD observed site-hours |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2021 | 114 | 40 | 268,468 | 242,607 | 75,338 |
| 2022 | 119 | 46 | 294,882 | 258,808 | 58,968 |
| 2023 | 111 | 50 | 302,109 | 270,160 | 51,049 |
| 2024 | 91 | 47 | 286,263 | 263,336 | 49,344 |

These are source-site-code counts, not independently verified physical monitoring locations. The PM25 values and 2021–2024 PM25 R counts reconcile to the pre-existing acquisition/L1A inventories. In the historical L0C 25-code Tier B candidate set, the existing R-only availability analysis yields mean concurrently observed coordinate groups of **16.82, 20.34, 22.18 and 20.91** for 2021–2024 respectively. The 25-code network remains a proposal, not an approved final site set. L1A's coordinate-group count is a geographic proxy and does not resolve replacement stations.

Joint same-site/hour mask counts for the 25-code candidate illustrate the incomplete feature network: PM25m+PM10m+NO2m has **93,515 / 124,426 / 148,577 / 135,252** observed station-hours in 2021–2024; PM25m+LAQN WSPD has **5,565 / 10,255 / 14,919 / 13,962**. PM25m+ERA5-Land temperature has **51,530** in 2021 and zero in the other three years. PM25m+ERA5-Land wind is zero throughout. PM25m plus all 12 source species is zero in this four-year window; complete-case removal would destroy the network. `joint_feature_availability.csv` includes all requested combinations, all 158 codes versus the 25-code candidate, both raw observed masks and R-only pollutant intersections. These are descriptive data-availability counts, not feature-selection or forecasting outcomes.

The complete-view integrity scan found **zero duplicate source-site/UTC-hour keys, UTC/year/interval errors, mask/value mismatches, or PM25 manifest-count discrepancies** across 5,540,112 rows. Static elevation is nonnull for every site-hour. Null physical IDs and first-publication times accurately express missing evidence. Full source checksums, original units, R/P/negative counts, long-gap source tables and dataset paths are detailed in [quality](data_quality_report.md), `integrated_integrity.json`, `integrated_coverage.csv`, `pollutant_coverage.csv` and `meteorology_coverage.csv`.

## Information policy and rights

**London-Operational: BLOCKED.** The final LAQN archive lacks historical first-publication/version data, and no issued UKV/ECMWF forecast with verified release metadata was acquired. **London-Latency-Simulated: BLOCKED.** No defensible publication-delay rule is documented or approved. **London-Retrospective: BUILT, PARTIAL WEATHER.** Its valid-time joins do not imply that values were known at a forecast origin. See [operational audit](operational_availability_report.md).

LAQN's [site-use notice](https://www.londonair.org.uk/london/asp/copyright.asp) permits informational/educational use but has limits and identifies local-authority ownership; the [ERG API terms v1.1](https://api.erg.ic.ac.uk/AirQuality/Information/Terms/pdf) restrict third-party API data sharing. Application to manual CSV, publication of aggregates/derived data and exact attribution still requires provider clarification. Raw and row-level LAQN data remain private/local. Open-Meteo's [free API terms](https://open-meteo.com/en/terms) allow noncommercial use with CC BY 4.0 attribution and rate limits; Copernicus/GLA notices are retained in prior source inventories. No claim of unrestricted LAQN redistribution is made.

## Next decision

The supervisor should review the partial retrospective weather coverage and decide whether to authorize a newly budgeted, source-appropriate ERA5/operational archive acquisition; separately resolve LAQN historical publication timing, meteorological P/wind convention, physical station identities, input units/QA and publication rights. Do not freeze the experimental protocol or start training from this view. See [unresolved issues](unresolved_issues.md).

**Reproduce:** use `d1d3_migrate.py` only after reviewing its path pairs; `d1d3_standardize.py air-quality` and `static`; `d1d3_process_weather.py`; `d1d3_reanalysis.py audit` and `process`; `d1d3_integrate.py`; then `d1d3_audit.py` with `verify`, `manifests`, `coverage`, `joint` and `integrity` (with `PYTHONPATH=london/.deps`). Every acquisition command is explicit and restartable. The producer scripts do not fit a model or create a final split.
