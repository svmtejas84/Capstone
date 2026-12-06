# D3 data integrity and completeness

The immutable historical acquisition manifests were rehashed after migration: **6,262/6,262** legacy source/processed/DEM/rejected-response or preserved-sample files matched their recorded SHA-256. The new D1–D3 per-file manifests were also rehashed; see `source_hash_verification.json` for the final count and any discrepancies. The migration record verifies the copied physical trees and legacy compatibility links; old manifests were not rewritten. `legacy_unmanifested_source.csv` hashes one extra pre-existing source sample and explicitly excludes it from accepted counts.

## Air quality

The standardized Parquet copies reconcile to **35,240,507** finite numeric LAQN source records: 33,310,678 for 2016–2025 and 1,929,829 for separate partial 2026. Their archived QA labels are 30,451,842 R and 4,788,665 P, with no unknown numeric QA in these copies. **156,048 negative values are retained**. The 2021–2024 integrated view retains all 12 source pollutant codes and separate value, observed-mask, QA and unit columns; missing secondary pollutants never remove PM2.5 hours. It does not harmonize source values or impute. PM25m and FINE, and PM10m and DUSTm, remain distinct. COm is returned in `mg m-3`, NOXm in `ug m-3 as NO2`; PM10m has different provider conversion labels. The original unit string is kept per observation and harmonized fields remain null pending a scientific conversion policy.

Historical station/species/year blank rows, longest gaps, QA, negatives and missingness remain in `../historical_acquisition/station_year_coverage.csv` and `station_monthly_coverage.csv`. This phase's `pollutant_coverage.csv` carries the audited 2016–2025 species/year counts and filter rule; `integrated_coverage.csv` contains the 2021–2024 site/year PM25 and meteorology masks. Source site codes are **not** assumed to be unique physical locations. The L1A identity register flags unresolved co-location/replacement relationships.

## Meteorology and static data

All 539,857 numeric LAQN weather rows are P in the acquired current CSV snapshot; their first-publication time is unknown. Source units are preserved. Open-Meteo ERA5-Land supplies three of eight requested fields for 35 coordinates during 2021 only; zero wind/pressure/precipitation values were returned. Its hourly timeline is complete for each downloaded 2021 coordinate, but geographic/year coverage is partial. Source-grid coordinates, original field units and null masks are retained. Neither source has an historical operational issue-time guarantee in this archive.

The Copernicus GLO-30 Public 2021 **digital surface model** source tiles remain under `data/raw/dem/`. The clipped raster and 254 station-coordinate samples are under `data/processed/static/`; **254/254 samples have elevations**. Every site-hour row in the 158-code integrated table has an elevation sample, but that does not resolve physical station identity or establish predictive utility. Elevations use WGS84 horizontal coordinates and EGM2008 heights; the source is not a bare-earth terrain model.

## Integrated checks

`integrated_integrity.json` records a complete read of all **5,540,112** station-hour rows for 2021–2024. For each year, source-site/UTC-hour keys are unique; timestamps are UTC and in the expected calendar year; interval ends equal starts plus one hour; 12 pollutant, seven LAQN weather and sampled reanalysis masks agree with value nullness. The PM25 observed count matches the integrated partition manifest. Physical IDs and first-publication times remain unset, as required by their unresolved evidence. There was no forward fill, interpolation, target imputation, forecast-origin feature selection, or split creation.

**Reproduce checks:** `PYTHONPATH=london/.deps python london/scripts/d1d3_audit.py verify`, `... integrity`, `... coverage`, and `... joint`. Existing London and new D1–D3 tests are run from `london/tests/`.
