# Gate L0B — historical PM2.5 method and quality audit

**Status, 2026-11-17: L0 remains open. Zero of 35 coverage candidates are fully VERIFIED; all 35 remain potentially eligible pending historical method evidence, and some pending ratification. The actual eligible count is UNKNOWN. Supervisor adjudication is required before any L1 work.** The historical 30-station target is not a hard stopping rule. No model or baseline was trained, no forecast scored, and no partition was chosen.

## Scope and counting

The [L0 inventory](../gate_l0/GATE_L0_REPORT.md) supplies 85 LAQN PM25 site codes and the frozen coverage screen: at least 17,520 distinct finite nonnegative observed hours during 2022–2025. Exactly **35** pass, with **916,633** such station-hours. L0B did not change this screen or the original raw API files. `VERIFIED` in this report means supported for the *full observed period* by a dated, station-specific approved model/method history, required correction, and usable quality evidence. A published instrument family for one year or a present-day webpage label is insufficient. `UNKNOWN` is neither a pass nor a rejection.

The [station audit](station_eligibility_l0b.csv) has one row per candidate, with separate coverage, historical method, quality, combined status, corrections, identity and references. The [2022 report](https://www.londonair.org.uk/london/reports/2022_LAQN_Report.pdf), Table 8 on printed page 19, names a PM2.5 instrument *family* for 29 of the 35: 12 FDAS/Fidas, nine FDMS and eight BAMH. Six have no 2022 PM2.5 family in that table: BT5, BT6, BT8 and CD1 have zero L0 PM25 hours in 2022, while CE3 and TL6 have 2022 hours but are absent from the table. BT8's separate 2022 **FINE TEOM*** entry is marked non-equivalent in that report; it does **not** describe a 2022 PM25 observation from BT8. The 2022 report says it divided Fidas annual results by 1.06 and marked non-equivalent methods with an asterisk. It does not identify each station's exact manufacturer/model, Method 11 setting, change dates, or whether every acquired API hourly value received the same correction. Later annual LAQN summary reports were not located on the provider's [annual-report listing](https://www.londonair.org.uk/london/asp/reports.asp?ReportType=LAQN_Annual_Report), whose latest listed annual summary is 2022.

[Defra's MCERTS method list](https://uk-air.defra.gov.uk/networks/monitoring-methods?view=mcerts-scheme) names approved *models*: Met One Smart Heated BAM 1020, Thermo Fisher FDMS models, and Palas Fidas 200/200E/200S **only with Method 11 and PM2.5 division by 1.06**. A family code alone does not prove the installed model or configuration. The present LAQN page labels 14 FDAS, ten BAMH, eight FDMS and three blank methods among these candidates. These are present labels, not 2022–2025 histories. GN6 is FDMS in the 2022 report but FDAS on the current LAQN page. Defra's present AURN PM2.5 method for BL0 is FIDAS while the 2022 LAQN report says FDMS; for CD1 Defra says BAM while the LAQN page says FDMS. Exact transition dates and source-series comparability remain unresolved. Consequently **historical instrument eligibility is UNKNOWN for 35/35**; none has evidence of a definite full-period incompatibility, so none is classified NOT VERIFIED.

| Evidence stage | Stations |
|---|---:|
Pass unchanged 17,520-hour coverage screen | 35 |
2022 PM2.5 family recorded in LAQN Table 8 | 29 |
Every L0-counted API hour has an official CSV R/P flag and matching value | 35 |
All L0-counted hours flagged ratified | 23 |
Mixture of ratified and provisional L0-counted hours | 12 |
At least 17,520 ratified hours, descriptive sensitivity only | 31 |
Full 2022–2025 model/configuration/correction history VERIFIED | **0** |
Combined fully VERIFIED | **0** |
Potentially eligible after provider evidence | **35** |

**Fewer than 30 stations are fully verified (0); this is an evidence shortfall, not a finding that fewer than 30 actually qualify.** The supervisor must decide how to resolve the unknowns. No eligibility rule or research scope was relaxed.

## Hour-level quality and negative readings

The acquired [LAQN API](https://api.erg.ic.ac.uk/AirQuality/help/operations/GetRawDataSitesSpeciesJSON) responses contain timestamp and value but no quality field. LAQN's official [manual-download help](https://www.londonair.org.uk/london/asp/datasite.asp?site=BQ9&cbxspecies1=PM25m&day1=1&month1=jan&year1=2022&day2=1&month2=jan&year2=2023&res=6&period=hourly&info=help) documents a per-reading `Provisional or Ratified` field. We fetched all **140 site-year hourly PM2.5 CSVs** from the official `downloadsite.asp` endpoint, saved them immutably outside Git, and recorded URLs, retrieval times, sizes and SHA-256 hashes in the [quality source manifest](quality_csv_manifest.csv). The [verification script](../../scripts/l0b_quality_audit.py) matched every one of the 916,633 L0-counted API hours to a CSV timestamp and R/P flag (zero absent hours; zero value differences exceeding 0.11 µg/m³). The [station-year audit](quality_station_year.csv) preserves detailed counts.

| Year | Ratified L0 hours | Provisional L0 hours | Stations with provisional L0 hours |
|---|---:|---:|---:|
| 2022 | 215,836 | 0 | 0 |
| 2023 | 231,287 | 17,020 | 3 |
| 2024 | 232,797 | 17,091 | 3 |
| 2025 | 155,475 | 47,127 | 11 |
| **Total** | **835,395** | **81,238** | **12 unique stations** |

BL0, BQ9 and BT4 carry substantial provisional hours in 2023–2025; CD1 also has 6,508 provisional hours in 2025. Their ratified-only observed counts are 7,400; 10,160; 10,621; and 12,228 respectively, below 17,520. This is a **sensitivity diagnostic**, not a changed eligibility threshold or a decision to discard provisional data. The other 31 have at least 17,520 ratified L0 hours, but still lack complete instrument histories. LAQN's [ratification explanation](https://www.londonair.org.uk/london/asp/datasite.asp?site=BQ9&cbxspecies1=PM25m&day1=1&month1=jan&year1=2022&day2=1&month2=jan&year2=2023&res=6&period=hourly&info=rati) says provisional values may change during subsequent checks; the existence of old provisional hours requires provider clarification rather than an assumption that they are final.

The CSVs also contain **5,527 negative numeric PM2.5 hours** across the 35 candidates; **5,511 are marked ratified and 16 provisional**. Ratified therefore does not imply nonnegative. L0 excluded these from its conservative 17,520-hour screen; counting them would leave the same 35 coverage candidates. We have not reclassified any negative reading as valid or invalid for final model use. The provider should explain the instrument-specific negative-reading and validated-hour convention. No imputed values were created.

## Station identity and duplicates

Four L0 candidates are AURN-labelled. Defra's [Automatic London Network description](https://uk-air.defra.gov.uk/networks/network-info?view=aln) identifies an AURN/LAQN overlap. Direct site-name, ID and near-identical coordinate crosswalks in the official site pages show these as the same physical monitoring locations, so no Defra row was added to the 35:

| LAQN code | Defra site | UK-AIR ID | EU ID | Current Defra PM2.5 label |
|---|---|---|---|---|
| BL0 | [London Bloomsbury](https://uk-air.defra.gov.uk/networks/site-info?site_id=CLL2) / CLL2 | UKA00211 | GB0566A | FIDAS |
| BQ9 | [London Bexley](https://uk-air.defra.gov.uk/networks/site-info?site_id=BEX) / BEX | UKA00238 | GB0608A | FIDAS |
| CD1 | [Camden Kerbside](https://uk-air.defra.gov.uk/networks/site-info?site_id=CA1) / CA1 | UKA00259 | GB0636A | BAM |
| HP1 | [London Honor Oak Park](https://uk-air.defra.gov.uk/networks/site-info?site_id=HP1) / HP1 | UKA00656 | GB1098A | FIDAS |

Defra site pages show pollutant start dates and *current* methods, but not a dated PM2.5 model replacement history; their start dates cannot be read as model start dates. The L0 coordinate audit found no two **coverage candidates** within 200 m. It did flag exact-coordinate historical/replacement code pairs BX9/BQ9 and KC1/KF1 in the wider 85-code inventory. Only BQ9 of those four codes is a coverage candidate, so the 35 count contains no known double-counted pair. Provider confirmation of replacement histories is still needed before geographic station selection.

## Descriptive simultaneous availability

The [availability script](../../scripts/l0b_availability.py) rebuilt a 35 × 35,064 UTC-hour Boolean matrix from immutable L0 raw files and asserted every L0 site count and the 916,633 total. It uses only nonnegative observed PM2.5 values and chooses no train/validation/test boundary. The [monthly station table](station_monthly_availability.csv), [monthly concurrency table](concurrent_monthly.csv), [full UTC-hour table](concurrent_utc_hour.csv), and [exact concurrent-count distribution](concurrent_distribution.csv) preserve the diagnostics.

Across 2022–2025, simultaneous observed candidates range from **16 to 33**, mean **26.14**, median **27**. The exact distribution has 419 UTC hours with 16–19 stations, 11,348 with 20–24, 17,258 with 25–29, and 6,039 with 30–33. Thus 30 or more are concurrently observed in **17.22%** of all UTC hours. Calendar-year mean concurrency is 24.64 in 2022, 28.35 in 2023, 28.45 in 2024 and 23.13 in 2025. These are coverage candidates, not certified instrument-eligible stations.

A complete 12-hour historical window means observed values at origin hour *t* and each of *t−1 ... t−11*. There are **859,336** such station-origin windows, **70.04%** of the 35 × 35,053 possible windows; per-station range **15,503–34,510**, median **25,691**. The [station window table](station_12h_windows.csv) and [horizon table](station_horizon_targets.csv) show source-only feasibility. Counts below are station-origin pairs with both a complete historical window and an observed target at *t+h*, with both hours inside 2022–2025:

| Horizon h (hours) | Complete history and observed target |
|---:|---:|
| 1 | 855,007 |
| 3 | 852,767 |
| 6 | 850,917 |
| 12 | 848,682 |
| 24 | 844,946 |

These counts say nothing about forecast accuracy, independent test design, or availability of wind and other future covariates at a real forecast origin. No model-ready imputation was generated.

## Licensing and provenance

The [LAQN API landing page](https://www.londonair.org.uk/LondonAir/API/Default.aspx) points to **Open Government Licence v2**, while the API's linked [terms PDF](https://api.erg.ic.ac.uk/AirQuality/Information/Terms/pdf), **version 1.1**, clause 9 bars making API data available to third parties. LAQN's separate [copyright and disclaimer page](https://www.londonair.org.uk/london/asp/copyright.asp) limits authorised use to informational and educational purposes, says the funding local authority owns the underlying data, and directs permission requests to ERG or the authority. Defra's [UK-AIR use page](https://uk-air.defra.gov.uk/about-these-pages) links OGL v2 in its body while its site footer says OGL v3. These statements do not establish that LAQN API raw data or LAQN manual CSVs may be redistributed in a research archive. The [official-document manifest](official_sources_manifest.csv) preserves the exact fetched pages/PDFs and hashes; raw observation JSON and quality CSVs remain ignored local files.

**Provider clarification needed:** Which terms and version govern 2022–2025 LAQN API PM25 JSON and manual CSV downloads as of this audit; does clause 9 prohibit release of raw hourly data, station-level derived coverage/quality metrics, or both; are academic reproduction packages permitted; and who can grant rights for local-authority/AURN-supplied data? Until answered, do not redistribute raw observations. This is a licensing ambiguity, not a determination of legal rights.

## Gate decision and recovery

L0B's bounded data-only verification is complete. The actionable blocker is a **station-by-station, dated PM2.5 instrument register** for 2022–2025: manufacturer/model/serial or equivalent stable instrument identity, operating and replacement dates, approved reference/equivalence certificate, Fidas Method 11 setting and correction applied to *hourly* series, plus the provider's treatment of remaining provisional and negative readings. The supervisor should request these records and licensing clarification from LAQN/ERG and, for BL0/BQ9/CD1/HP1, Defra; then adjudicate whether the available evidence supports a narrower replication. **Do not begin L1 automatically.** The 35 potentially eligible stations span 14 local authorities and 21 Roadside, eight Urban Background, two Suburban, two Industrial and two Kerbside sites, but their full historical eligibility is not yet established.

Starting repository commit for this audit: `cd42f7fcd295e6dcfea69120cea1ce86ef9ea2a7` on `research/controlled-validation-v5`. The final audit commit is recorded in [RESUME.md](../../logs/RESUME.md). Environment: Python 3.9.7, NumPy 1.26.4, requests 2.32.5, Beautiful Soup 4.10.0. The two fetch scripts are restartable and never replace an existing raw file; ignored persistent logs are under `london/logs/runs/`.

```sh
python london/scripts/l0b_fetch_sources.py
python london/scripts/l0b_fetch_quality.py
python london/scripts/l0b_quality_audit.py
python london/scripts/l0b_station_audit.py
python london/scripts/l0b_availability.py self-test
python london/scripts/l0b_availability.py report
```
