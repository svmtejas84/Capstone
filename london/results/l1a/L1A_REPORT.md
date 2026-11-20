# London Phase L1A — data integrity, station network and protocol feasibility

**Status: L1A descriptive audit complete; supervisor review required.** No model was trained, no baseline was fitted, no forecasting accuracy or skill metric was calculated, and no final temporal or geographic test set was selected or materialized.

## Recovery and integrity

Recovered branch `research/controlled-validation-v5` at acquisition commit `1f7e974a3411e5dfe40306c76eef05a2f9597617`. The working tree contained unrelated untracked Bengaluru archives/results and a notebook, which were preserved. No London acquisition task was interrupted and no download was repeated. Disk availability was approximately 91 GiB and available memory approximately 121 GiB. The acquisition checksum manifest lists 6,253 verified files, all `OK`, with no problems; raw ten-year and partial-2026 row totals reconcile to the committed acquisition manifest and Parquet manifests. See [integrity checks](data_integrity_checks.md).

## Station identity and measurement evidence

LAQN metadata inventories 158 source site codes. The PM25m series contains numeric observations at **78 source codes**, at **76 distinct exact-coordinate groups**. Those 76 coordinate groups are a geographic counting proxy; **the number of distinct physical monitoring locations and measurement series remains UNKNOWN** because exact co-location does not prove same instrument, and historical replacements/relocations are not dated comprehensively. Across all 158 metadata codes there are 148 exact coordinate points and 20 pairs at or below 100 m; these are flags, not merge instructions. The PM2.5 subset has two exact-coordinate code pairs: BQ9/BX9 and KC1/KF1. The four prior AURN crosswalk codes (BL0, BQ9, CD1, HP1) remain LAQN site identities and are not added a second time.

`station_identity_register.csv` preserves source code, provisional coordinate-location key, site name/type, authority, coordinates, stated operating interval, nearby code relationships, prior L0C tier and AURN crosswalk. Instrument/physical identity stays UNKNOWN unless authoritative evidence says otherwise. Tier A/B/C classifications are unchanged from L0C for the original 35 candidates: **A 0, B 27, C 8**. The other 123 LAQN codes were not historically tier-adjudicated and are marked `UNKNOWN_NOT_ASSESSED_OUTSIDE_L0C`.

## PM2.5 coverage and candidate network sizes

PM2.5 annual counts below are source codes with at least one finite numeric observation. R-only excludes P; combined is R+P. Annual observations include negative numeric values as observed; the 17,520-hour historical screen separately excludes negatives, preserving L0C comparability.

| Year | Codes with R | Codes with R+P | R numeric hours | R+P numeric hours |
|---:|---:|---:|---:|---:|
| 2016 | 25 | 26 | 164,330 | 172,428 |
| 2017 | 23 | 24 | 166,646 | 175,538 |
| 2018 | 23 | 25 | 160,406 | 177,391 |
| 2019 | 23 | 27 | 172,395 | 196,774 |
| 2020 | 30 | 34 | 202,780 | 231,425 |
| 2021 | 36 | 40 | 242,607 | 268,468 |
| 2022 | 39 | 46 | 258,808 | 294,882 |
| 2023 | 43 | 50 | 270,160 | 302,109 |
| 2024 | 42 | 47 | 263,336 | 286,263 |
| 2025 | 42 | 55 | 230,435 | 348,332 |

Across 2016–2025, 70 source codes have at least one R year, 58 at least two, 48 at least three, and 33 at least five. R+P gives 78, 61, 53, and 40 respectively. `pm25_network_inventory.csv` gives station-level histories; `pm25_annual_coverage.csv` gives annual counts.

For the historical **17,520 finite nonnegative hourly values during 2022–2025** screen, the expanded archive yields **31 codes R-only and 36 R+P**. Within the original L0C 35 codes, these remain **31 and 35**. Applying L0C measurement evidence yields 25 Tier B and 6 Tier C among the 31 R-only passers, and 27 Tier B plus 8 Tier C among the 35 combined passers. No Tier A exists. The expanded combined screen has one additional passer, **KC1**, outside the L0C evidence register; its status is UNKNOWN, not presumed eligible. The archive therefore supports a **25-code ratified Tier A+B candidate** and a **27-code R+P Tier A+B candidate**, neither fully reference-equivalence-certified. No station policy is approved by L1A.

## Simultaneous monitoring density

Counts below are distinct exact-coordinate groups per UTC hour. Colocated source-code observation masks are ORed to count a geographic coordinate once; underlying source records remain unmerged. The 25-code L0C and Tier A+B R-only sets are the same sites.

| Network mask | Mean locations/hour | Median | P10 | P90 | Min–max | Hours ≥10 | ≥15 | ≥20 | ≥25 | ≥30 | ≥40 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All 78 PM2.5 codes, R+P (availability reference only) | 27.52 | 27 | 19 | 38 | 12–46 | 100.00% | 99.94% | 83.41% | 57.68% | 43.13% | 5.57% |
| Tier A+B 27-code candidate, R+P | 14.46 | 14 | 7 | 24 | 2–27 | 58.96% | 48.43% | 35.77% | 8.56% | 0% | 0% |
| Tier A+B 25-code candidate, R-only | 13.24 | 11 | 7 | 22 | 2–25 | 58.57% | 41.50% | 23.93% | 0.44% | 0% | 0% |

The full network averaged 35.12 locations/hour in 2022–2025. The Tier A+B 27-code R+P candidate averaged 21.41; the 25-code R-only candidate averaged 18.97. In 2025, the full network averaged 39.76 R+P coordinate locations/hour, whereas the 25-code R-only candidate averaged 12.47. The change over time and R/P mixture mean nominal station count alone overstates effective contemporaneous density. `annual_network_density.csv` contains annual mean, median, P10/P90, min/max and all requested thresholds. `concurrent_station_availability.csv` is the hourly mask source for those summaries.

## Multi-pollutant features

The archive contains 12 pollutant codes with numeric values. Units below are LAQN-returned strings, not harmonized instrument-native units. PM25m and FINE are distinct codes; PM10m and non-reference-equivalent DUSTm are not merged. PM1m and TSPm have no ratified observations in the aggregate export; DUSTm is labelled non-reference-equivalent and has no ratified rows. BENZm has no numeric hourly values. Instrument/equivalence limits remain station-specific and unresolved.

| LAQN code | Species | Returned unit | Numeric values | R values | Years |
|---|---|---|---:|---:|---|
| PM25m | PM2.5 | ug m-3 | 2,453,610 | 2,131,903 | 2016–2025 |
| PM10m | PM10 | ug/m3; ug m-3 reference equiv by 1.3 factor; ug m-3 reference equiv by VCM | 5,534,021 | 5,299,558 | 2016–2025 |
| FINE | Fine particulate; distinct code | ug/m3 | 982,640 | 496,594 | 2016–2025 |
| NO2m | NO2 | ug m-3 | 7,079,176 | 6,856,158 | 2016–2025 |
| NOm | NO | ug m-3 | 7,070,618 | 6,804,698 | 2016–2025 |
| NOXm | NOx as NO2 | ug m-3 as NO2 | 6,982,125 | 6,793,197 | 2016–2025 |
| O3m | O3 | ug m-3 | 1,438,361 | 1,308,362 | 2016–2025 |
| SO2m | SO2 | ug m-3 | 503,803 | 449,424 | 2016–2025 |
| COm | CO | mg m-3 | 156,694 | 109,754 | 2016–2025 |
| PM1m | PM1 | ug/m3 | 543,424 | 0 | 2016–2025 |
| TSPm | Total suspended particulates | ug/m3 | 540,277 | 0 | 2016–2025 |
| DUSTm | DUST; non-reference-equivalent | ug m-3 non reference equiv | 25,929 | 0 | 2016–2019 |

The returned PM10 unit string varies among ordinary `ug/m3` and two provider-labelled reference-equivalent/correction forms. This is evidence of heterogeneous source processing; the same-site/hour table is an availability intersection and does not harmonize concentrations. Any use of these rows needs instrument/date-specific interpretation and an approved unit policy. `pollutant_annual_coverage.csv` includes each species/year's numeric and blank rows, R/P counts, station/coordinate coverage, bounds and returned unit strings.

On the 25-code L0C R-only network, same-site/hour R availability is 76.3% for PM2.5+PM10, 80.6% for PM2.5+NO2, and 69.4% for PM2.5+PM10+NO2, relative to observed R PM2.5 station-hours. PM2.5+SO2 is 0.54%; PM2.5+CO is zero. The 27-code R+P candidate has 78.2%, 79.0%, and 68.7% for the same first three combinations; PM2.5+CO remains zero. Across the full 78-code PM2.5 universe, the exact five-pollutant Bengaluru set has only 7,466 R same-site/hour intersections (0.35% of PM2.5 R site-hours, from the acquisition mask summary); it is not feasible as a common complete feature set for the 25/27 candidate networks without missing-channel handling.

**Options for supervisor review:** (A) reproduce PM2.5/PM10/NO2/SO2/CO plus weather/static channels, but complete common five-pollutant availability collapses in the candidate networks; (B) smaller PM2.5+PM10+NO2 set retains about 69–70% of primary PM2.5 R+P/R site-hours, but changes feature parity and still has missingness; (C) retain stations and explicitly represent missing predictors, which preserves network breadth but adds missingness semantics and potential station/time confounding. L1A neither chooses nor implements an option. Secondary pollutants do not determine PM2.5 station inclusion.

## Temporal and geographic feasibility

Three UTC chronological schedules with 24 h boundary embargo proposals, station-mask counts and observation totals are in [temporal candidates](temporal_protocol_candidates.md). They illustrate that the fixed 25-code primary candidate has R observations at 15 codes in 2016–2020, 21 in 2021, and 25 in 2022–2025. Their target-hour sums are raw availability only, with embargo-edge hours not subtracted. Schedule A (2016–2020 train, 2021 validation, 2022–2025 test) and C (2016–2020 train, 2021–2022 validation, 2023–2025 test) are candidates for review; neither is selected.

The PM2.5 locations form dense central/east and riverside clusters with thinner outer-area coverage; source types among 78 codes are Roadside 38, Urban Background 23, Kerbside 8, Suburban 6, Industrial 3. There are 76 exact-coordinate groups, but instrument/location replacement identity remains uncertain. Leave-one-location-out, coordinate-only spatial blocks, and a fixed stratified unseen-location group are discussed in [spatial holdout candidates](spatial_holdout_candidates.md). No holdout site was selected.

Station-density levels 5/10/15/20 are technically sampleable within the 25-code Tier A+B R-only pool, but a five-location fixed evaluation set leaves no more than 20 training locations, and 20-location training leaves little room for an unseen set. Balanced coordinate/type strata and fixed-seed repeated sampling on common dates are recommended for protocol review; the subset must be selected without pollution values or model outcomes. Historical network growth is confounded by date, QA, site type and instruments. See [density feasibility](density_experiment_feasibility.md).

## DEM and weather

The Copernicus GLO-30 Public 2021 product is a WGS84/EGM2008 DSM, not bare terrain. It has approximately 30 m horizontal posting, two source tiles and a 10 km buffered Greater London clip. All 254 metadata station coordinates have valid nearest-cell samples. Five independent direct raster checks agree with the saved four-decimal samples to less than 0.00005 m. Source and clip hashes passed. It is technically usable as a static geographic descriptor, subject to DSM, mixed-epoch and vertical-datum caveats; it has no demonstrated predictive value. See [DEM verification](dem_verification.md).

The corrected architecture's weather registry and a bounded future ERA5/ERA5-Land acquisition proposal are in [meteorology requirements](meteorology_requirements.md). No weather was downloaded. Reanalysis is not an operational forecast; hourly issue-time availability, release latency, London wind convention, and data cutoff remain unresolved. London LAQN timestamps are explicitly documented as GMT and interpreted as UTC with no daylight-saving shift; Bengaluru half-hour conventions were not reused.

## Licensing and decisions

The LAQN current copyright page (accessed 2026-11-20) limits use to informational/educational purposes, says observations under 12 months remain subject to ratification, and identifies funding local authorities as data owners. The separate ERG API Terms v1.1 clause 9 prohibits making API data available to third parties. Application of API terms to manual CSV exports, rights in contributed records, aggregate publication, sharing and trained parameter publication need written provider clarification. Raw observations remain local. Full activity-by-activity review and the provider questions are in [licensing review](licensing_review.md).

Supervisor decisions are listed in [unresolved decisions](unresolved_decisions.md): Tier B use, provisional policy, handling the new KC1 candidate, identity resolution, primary features, chronological design, geographic holdout, density sampling, weather semantics, and LAQN use/publication terms. There is no fully historically certified Tier A station under the existing evidence. L1A supports feasibility analysis but does not by itself establish that the study can proceed under a particular primary measurement standard.

## Reproduction

```sh
PYTHONPATH=london/.deps python london/scripts/l1a_diagnostics.py
PYTHONPATH=london/.deps python -m unittest discover -s london/tests -p 'test_l1a_*.py' -v
```

The data-only script uses partitioned observed-only Parquet and existing L0C inventories. It writes masks and aggregate reports only. `l1a_output_manifest.csv` hashes the generated reports/tables. The derived hourly concurrency file is large and remains local; its hash and size are recorded in the manifest. Raw observations, Parquet and raster files are excluded from Git. The final station network, features, split and density protocol all remain for supervisor adjudication.
