# London expanded historical archive — acquisition report

**Status:** acquisition complete for the bounded LAQN hourly pollutant inventory and October 2026 partial-year extract. This is a data availability report; it contains no model fitting, protocol selection, or forecasting performance. All source readings remain local and raw data are excluded from Git.

## Recovery and provenance

- Branch: `research/controlled-validation-v5`.
- Starting repository commit before this phase: `a9da65e8cbc0accf2a721eebe794ef06cc6342f5`.
- Ten-year window: `[2016-01-01 00:00 UTC, 2026-01-01 00:00 UTC)`.
- LAQN official site/species forms: 158 station codes and 856 site/species pairs, including codes with no numeric values. The forms exposed 13 pollutant/particulate and 7 meteorological codes. Seven meteorological codes are inventoried but no meteorology records were downloaded in this phase.
- Ten-year raw manifest: 541 accepted partitions, SHA-256 and request URL per file; 2,218,438,270 bytes. Eight first-pass long-window responses containing an ASP buffer error are retained and hashed separately in `rejected_response_manifest.csv`; they were excluded from counts. Nine complete long-window responses were reused. The final partitions were checked for complete requested end hour, correct site, selected species, parseable timestamp, numeric fields, and checksum.
- LAQN return labels were mapped through a deterministic source-code/return-label crosswalk and checked against every request's selected species set. Source labels/codes were preserved separately; PM25m/PM2.5 and FINE, PM10m/PM10 and DUSTm/DUST were not merged.
- Raw observations: 51,428,328 returned hourly rows, including 18,117,650 blank-value rows. Numeric observations: **33,310,678**, comprising **30,249,648 R**, **3,061,030 P**, **0 unknown QA**, and **140,618 negative numeric values**. Negative values were retained. No QA-unknown numeric observations occurred in the acquired 2016–2025 responses.
- Analytical Parquet: 4535 hashed source/year/species files, 33,310,678 rows, 452,364,437 bytes compressed. Row count reconciles exactly to the numeric source values. The archive keeps source values as text, returned Units, source time text, UTC interpretation, QA status and raw-source checksum; there is no imputation or downstream unit conversion.
- Python 3.9.7, requests 2.32.5, Beautiful Soup 4.10.0, pandas 2.3.3, PyArrow 21.0.0, NumPy 1.26.4. DEM isolated environment: rasterio 1.4.3, NumPy 2.0.2, Shapely 2.0.7 and pyproj 3.6.1. Full pins: `london/requirements_historical.txt`.

## Species and ten-year coverage

The inventory has 11 source codes with numeric hourly observations in all ten calendar years (COm, FINE, NO2m, NOXm, NOm, O3m, PM10m, PM1m, PM25m, SO2m, TSPm). `DUSTm` has observations in fewer years; `BENZm` is listed by one site form but the returned rows contain no numeric values. Species summaries keep the LAQN measurement codes distinct.

| source code | meaning | site codes with observations | years with observations | observed values | status |
| --- | --- | --- | --- | --- | --- |
| BENZm | Benzene (ug/m3) | 0 | 0/10 | 0 | No numeric hourly values returned |
| BP | Barometric Pressure (mBar) | 0 | 0/10 | 0 | METADATA ONLY; not acquired |
| COm | CO | 3 | 2016–2025 (10/10) | 156,694 | Observed in all ten calendar years |
| DUSTm | DUST | 1 | 2016–2019 (4/10) | 25,929 | Partial years |
| FINE | FINE | 18 | 2016–2025 (10/10) | 982,640 | Observed in all ten calendar years |
| NO2m | NO2 | 104 | 2016–2025 (10/10) | 7,079,176 | Observed in all ten calendar years |
| NOXm | NOX | 103 | 2016–2025 (10/10) | 6,982,125 | Observed in all ten calendar years |
| NOm | NO | 104 | 2016–2025 (10/10) | 7,070,618 | Observed in all ten calendar years |
| O3m | O3 | 27 | 2016–2025 (10/10) | 1,438,361 | Observed in all ten calendar years |
| PM10m | PM10 | 84 | 2016–2025 (10/10) | 5,534,021 | Observed in all ten calendar years |
| PM1m | PM1 | 15 | 2016–2025 (10/10) | 543,424 | Observed in all ten calendar years |
| PM25m | PM2.5 | 55 | 2016–2025 (10/10) | 2,453,610 | Observed in all ten calendar years |
| RAIN | Rainfall (mm) | 0 | 0/10 | 0 | METADATA ONLY; not acquired |
| RHUM | Relative humidity (%) | 0 | 0/10 | 0 | METADATA ONLY; not acquired |
| SO2m | SO2 | 12 | 2016–2025 (10/10) | 503,803 | Observed in all ten calendar years |
| SOLR | Solar Radiation (W/m2) | 0 | 0/10 | 0 | METADATA ONLY; not acquired |
| TMP | Temperature (oC) | 0 | 0/10 | 0 | METADATA ONLY; not acquired |
| TSPm | TSP | 15 | 2016–2025 (10/10) | 540,277 | Observed in all ten calendar years |
| WDIR | Wind Direction (oN) | 0 | 0/10 | 0 | METADATA ONLY; not acquired |
| WSPD | Wind Speed (m/s) | 0 | 0/10 | 0 | METADATA ONLY; not acquired |

No 15-minute or daily archive was requested. The official form offers hourly averaging; the available metadata did not identify a pollutant represented only at daily resolution. If later station-specific evidence identifies daily-only observations, they remain an acquisition gap rather than being upsampled.

### PM2.5 year coverage

The 2022–2025 union recovers all **35 previous two-year coverage candidates** with numeric PM25m values. The year counts below are source site codes and exact coordinate points, not adjudicated unique physical instruments; the source identity file flags co-located/replacement codes. Coverage reflects current LAQN manual-export snapshots and can differ from the earlier frozen API/L0B extract after ratification or source refresh.

| year | LAQN site codes | exact coordinate points | numeric PM2.5 hours | R | P |
| --- | --- | --- | --- | --- | --- |
| 2016 | 26 | 26 | 172428 | 164330 | 8098 |
| 2017 | 24 | 23 | 175538 | 166646 | 8892 |
| 2018 | 25 | 24 | 177391 | 160406 | 16985 |
| 2019 | 27 | 26 | 196774 | 172395 | 24379 |
| 2020 | 34 | 32 | 231425 | 202780 | 28645 |
| 2021 | 40 | 39 | 268468 | 242607 | 25861 |
| 2022 | 46 | 45 | 294882 | 258808 | 36074 |
| 2023 | 50 | 50 | 302109 | 270160 | 31949 |
| 2024 | 47 | 47 | 286263 | 263336 | 22927 |
| 2025 | 55 | 55 | 348332 | 230435 | 117897 |

### Joint pollutant availability

The following sums count same-site, same-hour observation-mask intersections across 2016–2025; they are not forecasts or scored outcomes. R-only includes ratified numeric values; R+P includes both provider statuses. Shares use the corresponding PM2.5 observed station-hour total.

| quality_policy | feature_combination | observed_station_hours | joint_share_of_PM25 |
| --- | --- | --- | --- |
| R_ONLY | Bengaluru pollutant channels | 7466 | 0.35% |
| R_ONLY | PM2.5 | 2131903 | 100.00% |
| R_ONLY | PM2.5+NO2 | 1685251 | 79.05% |
| R_ONLY | PM2.5+PM10 | 1550685 | 72.74% |
| R_ONLY | PM2.5+PM10+NO2 | 1388706 | 65.14% |
| R_PLUS_P | Bengaluru pollutant channels | 7466 | 0.30% |
| R_PLUS_P | PM2.5 | 2453610 | 100.00% |
| R_PLUS_P | PM2.5+NO2 | 1883641 | 76.77% |
| R_PLUS_P | PM2.5+PM10 | 1794161 | 73.12% |
| R_PLUS_P | PM2.5+PM10+NO2 | 1520549 | 61.97% |

`station_year_coverage.csv`, `station_monthly_coverage.csv`, `pollutant_year_coverage.csv`, `data_quality_summary.csv`, and `joint_feature_availability.csv` provide source-level annual/monthly counts, blanks, QA status, negative values, gaps, units and filtering rules. `station_species_inventory.csv` includes all form species/site pairs and distinguishes no numeric result from metadata-only meteorology.

## Station coverage and identity

- 158 LAQN site codes with a pollutant association in the forms; 157 site codes returned at least one numeric pollutant value during 2016–2025.
- Site-type composition among site codes with numeric pollutant data: Roadside: 82, Urban Background: 35, Suburban: 15, Kerbside: 15, Industrial: 10.
- LAQN metadata has 148 distinct exact coordinate points among the 158 codes; co-location/replacement labels mean the 158 codes are not proven to be 158 distinct physical locations. `station_identity_candidates.csv` lists 20 pairs within 100 m; 12 have identical reported coordinates. No source series were merged. Prior L0B crosswalked four AURN-labelled candidates; this phase did not duplicate their observations from Defra.
- PM2.5 coverage is less extensive than the whole-pollutant inventory: 26 site codes with observations in 2016 and 55 in 2025. The 35 previously screened 2022–2025 coverage candidates are present in the current PM25m snapshot. These are availability counts, not new instrument eligibility decisions.

## DEM

Acquired Copernicus DEM GLO-30 Public (2021) source tiles for N51 W001 and N51 E000, a Greater London Authority polygon and layer metadata. This product is a **DSM** containing buildings and vegetation, not a bare-earth DTM. The two tiles total 63,617,734 bytes; the buffered 10 km Greater London clip is 12,218,799 bytes at native postings of 0.0004166667° × 0.0002777778° in EPSG:4326, with EGM2008 heights. Bounds, NoData, valid range, hashes and CRS are in `dem_spatial_metadata.json`. Nearest native-cell samples succeeded for **254/254** coordinates in LAQN metadata. This does not establish predictive value.

## 2026 partial year

The separate January–October 2026 manifest contains 106 accepted site/species requests for 83 sites, 1,929,829 numeric observations, 141,895,422 raw bytes, and R/P/unknown statuses in `partial_2026_coverage.csv`. The separate analytical copy has 356 Parquet parts and 26,301,167 bytes, with 1,929,829 rows. This interval ends 2026-11-01 UTC (last complete month before acquisition) and is excluded from all ten-year totals.

## Units, QA and limitations

The LAQN download response reports values to five decimal places and an explicit `Units` field, along with R/P. Its help says selected mass/volumetric output can use standard conversion factors and particulate unit labels can identify gravimetric conversion. This pipeline requests `units=ugm3` when available and preserves the returned numeric text and unit string byte-for-byte in the raw CSV; the analytical copy preserves both without additional conversion. A bounded BQ9 PM10 check with the optional units parameter omitted returned the same first-hour value/unit as the archive. The returned LAQN units should therefore be treated as the provider's chosen export units, not assumed to be an unprocessed instrument-native unit. Unit harmonization must be explicit in any later protocol.

The acquired P/R fields preserve provisional and ratified rows; LAQN states P can change during QA and R has completed its QA/QC procedure. This does not certify historical model equivalence or comparability across instrument replacements. Current instrument labels and the L0C evidence tiers remain as previously adjudicated; no new eligibility rules are applied. The 2016–2025 coverage inventory includes all returned site codes without imputing missing values.

## Licensing

LAQN's copyright statement allows informational and educational use, consistent with this local academic research archive, but identifies local authorities as data owners. Raw public redistribution remains unresolved because LAQN API terms v1.1 clause 9 restricts third-party availability of API data while LAQN also links OGL language; whether the API clause applies to manual CSV export and which rights holder controls contributed records remain unclear. The new raw observations were not committed or uploaded. Non-reconstructive derived coverage statistics appear distinguishable from raw hourly records, but public disclosure requirements need provider confirmation. The exact questions and source-specific terms are in `licensing_status.md`. Copernicus and GLA boundary source terms are documented separately with attribution requirements.

## Meteorology and emissions

No meteorology archive was downloaded. Feasible candidates are ERA5 hourly 10 m u/v wind, gust, 2 m temperature/dewpoint, surface pressure, precipitation and radiation (0.25° global grid) or ERA5-Land (0.1° grid; native resolution about 9 km); both are hourly historical reanalysis with CC-BY terms. Reanalysis is delayed and revised, so operational forecast-origin availability is not established. LAQN WSPD/WDIR/TMP/BP/RAIN/RHUM/SOLR station codes were inventoried only. The 2022 LAEI provides annual gridded/road-link estimates but not observed hourly source rate Q. No emissions allocation or Q feature was constructed. See `meteorology_feasibility.md`.

## Reproducibility and remaining issues

Tests cover request construction, response truncation, source-code preservation, UTC timestamp parsing, checksums, duplicate detection, QA/value accounting, feature intersections, coordinate transforms, DEM sampling and co-location flags. Run:

```sh
PYTHONPATH=london/.deps python -m unittest discover -s london/tests -p 'test_historical_*.py' -v
python london/scripts/historical_archive.py self-test
python london/scripts/historical_2026.py plan
python london/scripts/historical_2026.py report
python london/scripts/historical_coverage.py summarize
python london/scripts/historical_coverage.py reconcile
python london/scripts/historical_coverage.py joint
python london/scripts/historical_identity.py
PYTHONPATH=london/.deps python london/scripts/historical_dem.py self-test
PYTHONPATH=london/.deps python london/scripts/historical_dem.py build
python london/scripts/historical_parquet.py
python london/scripts/historical_summary.py
python london/scripts/historical_report.py
python london/scripts/historical_verify.py
```

Longer than 10 years was not acquired. Black carbon was not exposed in the LAQN site forms reviewed; this does not establish that no separate London programme has black-carbon data. The 2026 extract may contain provisional values and is explicitly partial. Raw LAQN redistribution permission remains unresolved. Site-code co-location and historic replacement mapping require authoritative identity review before station counts are used as counts of unique physical monitors. No meteorology, daily-only separate archive, external forecast, station-test split, model input tensor or training result was created.

The ten-year raw-source bytes, including rejected responses kept for provenance, occupy approximately 2.12 GiB on disk; the accepted ten-year export bytes total 2,218,438,270. The 2026 partial raw files and historical L0/L0B data add to this local figure. The workspace had over 90 GiB free before acquisition; no storage constraint was reached. Source hashes and exact bytes are in the manifests. Repository starting commit is the provenance anchor; the final London-only review commit is recorded in the session response and action log.

**Current gate:** L1-DATA acquisition complete. This does not authorize experimental protocol freezing, training or forecasting evaluation. Supervisor review should decide whether and how the wider multi-pollutant archive, provider output units, temporal resolution, station co-location and LAQN data terms fit a future independent protocol.
