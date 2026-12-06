# Gate L0C — measurement standard and final station-eligibility evidence

**Audit date:** 2026-11-18. **Verdict:** The acquired LAQN data support a *potentially feasible, qualified* London forecasting protocol using ratified observations and a documented Tier B evidence standard, but they do **not** establish a fully reference/equivalent, historically verified station set. The supervisor must approve the measurement tier, quality policy and protocol gate before any L1 work. **Tier A: 0; Tier B: 27; Tier C: 8.** Tier C means insufficient documentation, not proven ineligible. No model, baseline, λ sweep, forecast evaluation or test-station selection occurred.

## Recovery, provenance and scope

Recovered `research/controlled-validation-v5` at `39d48be8ffb5e845e651e2f7b6958c9c25ecaf30`; London files were unchanged, while unrelated untracked Bengaluru files were left untouched. All **394 L0 API/source**, **140 L0B quality CSV**, and **15 L0B official-document** SHA-256 hashes matched their manifests. Three bounded additional Defra documents were archived immutably under ignored `london/data/raw/l0c_sources/` and hashed in [additional_sources_manifest.csv](additional_sources_manifest.csv). Scripts and source manifests are linked below. Environment: Python 3.9.7, NumPy 1.26.4, requests 2.32.5, Beautiful Soup 4.10.0. The completed audit commit is recorded in [RESUME.md](../../logs/RESUME.md).

The L0/L0B facts were independently rechecked from immutable source files: **85 LAQN PM25 codes**, **35 stations** with at least **17,520 distinct finite nonnegative hourly values during 2022–2025**, and **916,633** such candidate station-hours. The [official manual CSV quality field](https://www.londonair.org.uk/london/asp/datasite.asp?site=BQ9&cbxspecies1=PM25m&day1=1&month1=jan&year1=2022&day2=1&month2=jan&year2=2023&res=6&period=hourly&info=help) yields **835,395 R**, **81,238 P**, **zero unknown-flag counted hours**, and no mismatch with the L0 API hourly availability mask. The L0B claim of **6,039 hours with ≥30 simultaneous stations** is correct, but that is **17.22%**, not the approximately 16.4% stated in the L0C assignment. L0C uses the exact 35,064-hour denominator.

Every numerical L0C table includes `data_source` and `filter_rule` columns. The [diagnostic script](../../scripts/l0c_diagnostics.py) uses numeric values only to determine whether an observation exists and whether it is negative; it never computes pollution outcomes, predictions or errors. `R`/`P` are the official CSV's ratified/provisional codes, not invented QA labels. Masks use UTC hour-start timestamps, matching L0B's verified API/CSV alignment. No imputations or partition boundaries were introduced.

## Measurement evidence and proposed tiers

[LAQN's ratification explanation](https://www.londonair.org.uk/london/asp/datasite.asp?site=BQ9&cbxspecies1=PM25m&day1=1&month1=jan&year1=2022&day2=1&month2=jan&year2=2023&res=6&period=hourly&info=rati) describes automatic screening, analyst review and later calibration/service/audit checks before final ratification. An R flag supports the *observation's* QA status; it does not prove the installed historical PM2.5 model or equivalence configuration. [Defra's 2023 network QA procedure](https://uk-air.defra.gov.uk/assets/documents/reports/cat09/2309281140_All_Networks_QAQC_Document_2023.pdf) documents AURN methods and periodic ratification, but it does not certify every locally funded LAQN station. [Defra's approved-method list](https://uk-air.defra.gov.uk/networks/monitoring-methods?view=mcerts-scheme) identifies specific eligible models and corrections, including Palas Fidas Method 11 with PM2.5 division by 1.06; the generic family label FDAS does not verify that setting at a particular station. The [2024 ongoing-equivalence report](https://uk-air.defra.gov.uk/assets/documents/reports/cat05/2509300425_2024_Ongoing_Particulate_Matter_Equivalence_Report.pdf) tests methods at dedicated sites; it is not a 35-station instrument register.

The [2022 LAQN report](https://www.londonair.org.uk/london/reports/2022_LAQN_Report.pdf), Table 8 on printed page 19, records the PM2.5 family for **29** candidates: 12 FDAS/Fidas, nine FDMS, eight BAMH. It says its 2022 Fidas annual results were divided by 1.06, but does not establish the correction of each downloaded *hourly* value in 2022–2025. Present-day LAQN/Defra pages do not supply model replacement dates. The [measurement evidence register](measurement_evidence_register.csv) separates published family evidence, unknown exact model/configuration/effective dates, correction evidence and the proposed tier for every station.

| Tier | Proposed evidence standard | Count | What it permits now |
|---|---|---:|---|
| A — historically verified | Dated station-specific PM2.5 model/method, applicable equivalence/correction and observation QA for the intended period | **0** | No station can yet be called fully reference/equivalent over its observed historical interval. |
| B — network-supported, partially verified | At least one R hour; 2022 LAQN PM2.5 family recorded; no contradictory known family label after normalising FDAS/FIDAS and BAMH/BAM | **27** | Candidate for a qualified study if the supervisor accepts incomplete later model/correction dates. Not an equivalence certification. |
| C — insufficiently documented | No 2022 PM2.5 family for the candidate series, or known family labels disagree without a dated transition | **8** | Pending evidence, not rejected as scientifically unusable. |

Tier C codes: **BL0, BT5, BT6, BT8, CD1, CE3, GN6, TL6**. BL0 and GN6 have an undated family-label change/disagreement. CD1 has conflicting present LAQN/Defra labels and no 2022 candidate PM25 hours. BT5/BT6/BT8 begin PM25 candidate observations after 2022; CE3/TL6 have 2022 PM25 hours but are absent from the 2022 table. BT8's separate starred **FINE TEOM** 2022 record is not evidence of an incompatible later PM25 series. The [unresolved evidence register](unresolved_evidence.md) gives station-specific questions. The four AURN-labelled candidates remain the same LAQN physical locations, not additional stations.

**The tiers are evidence classifications, not an approved station-inclusion policy.** No candidate has a complete station-specific manufacturer/model, operating interval, correction and equivalence certificate across all relevant years. No incompatible 2022–2025 **PM25** series has been demonstrated. The count of fully verified stations is zero; the actual scientifically usable count remains subject to the supervisor's chosen evidence standard.

## Quality policy and the unchanged coverage screen

The historical screen remains **17,520 observed hourly PM2.5 values** in the four-year period. The policy comparisons below are not new thresholds. The [station eligibility table](station_eligibility_l0c.csv), [ratified-only station/year/gap table](ratified_only_coverage.csv), [monthly R/P table](monthly_quality_availability.csv) and [policy sensitivity table](quality_policy_sensitivity.csv) show the separate data policies.

| Policy among the 35 L0 coverage candidates | Observed station-hours | Stations ≥17,520 | Tier A ≥17,520 | Tier A+B ≥17,520 | Tier C ≥17,520 |
|---|---:|---:|---:|---:|---:|
| Nonnegative R only | **835,395** | **31** | **0** | **25** | **6** |
| Nonnegative R+P | **916,633** | **35** | **0** | **27** | **8** |
| Signed finite R sensitivity, including ratified negatives | 840,906 | 31 | 0 | 25 | 6 |
| Signed finite R+P sensitivity, including negatives | 922,160 | 35 | 0 | 27 | 8 |

The four stations falling below 17,520 on **R-only nonnegative** hours are BL0 (7,400 R), BQ9 (10,160), BT4 (10,621) and CD1 (12,228). Their R+P totals pass the historical screen. This does **not** make provisional measurements invalid; it shows the impact of excluding unratified observations from a proposed primary analysis. R-only observed hours by year are **215,836 / 231,287 / 232,797 / 155,475** for 2022–2025, compared with combined **215,836 / 248,307 / 249,888 / 202,602**. In 2025, 27 candidates have at least one R nonnegative hour, versus 32 with R+P, so temporal support is uneven. The station/year table preserves first/last UTC observations, annual totals and long-gap diagnostics. Across 35 stations, the median **maximum full-calendar missing run** is **6,624 hours** under R-only versus **6,599 hours** under R+P; these include periods before commissioning and after closure and are not equipment-uptime measures. Within each station's observed span, 26 R-only stations have an internal gap ≥168 hours and 17 have one ≥720 hours. No chronological split was chosen.

There are **5,527 finite negative** candidate CSV readings: **5,511 R** and **16 P**. They were excluded by the historical L0 *nonnegative* screen, but their R flags show that negative is not synonymous with unratified. [Defra's 2023 AURN QA procedure](https://uk-air.defra.gov.uk/assets/documents/reports/cat09/2309281140_All_Networks_QAQC_Document_2023.pdf), section 6.1.8/PM checks, permits some negative values within method detection uncertainty and rejects more extreme negatives; the [Defra fine-particle expert report](https://uk-air.defra.gov.uk/assets/documents/reports/aqeg/pb13837-aqeg-fine-particle-matter-20121220.pdf) discusses FDMS negative components that can pass ratification. Neither establishes a site-specific limit or the convention for every local LAQN instrument. The signed-value sensitivity changes **no** station's 17,520-hour result. Do not clip negatives or silently recode them in any later data-engineering phase.

## Effective temporal density and targets

The [concurrency summary](concurrency_summary.csv) and [full count distribution](concurrency_distribution.csv) use all **35,064** UTC hours, including hours with no eligible set members. Values below are simultaneous observed stations, not a model score or density pass/fail test. `A+B R-only (25)` restricts to the Tier A+B stations that individually clear 17,520 R hours; `A+B R-only (27)` retains all Tier B for policy sensitivity.

| Set / observation mask | Stations | Mean | Median | p10 / p90 | Hours ≥10 | ≥15 | ≥20 | ≥25 | ≥30 |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| All 35, R+P | 35 | 26.14 | 27 | 21 / 30 | 100.00% | 100.00% | 98.81% | 66.44% | 17.22% |
| All 35, R only | 35 | 23.82 | 25 | 16 / 28 | 100.00% | 96.94% | 80.97% | 58.74% | 3.90% |
| Tier A, R only | 0 | 0 | 0 | 0 / 0 | 0% | 0% | 0% | 0% | 0% |
| Tier A+B, R+P | 27 | 21.29 | 22 | 15 / 25 | 100.00% | 90.81% | 78.21% | 19.89% | 0% |
| Tier A+B, R only (27) | 27 | 19.45 | 21 | 11 / 24 | 98.61% | 81.15% | 64.84% | 6.82% | 0% |
| **Tier A+B, R only (25)** | **25** | **18.85** | **20** | **11 / 23** | **98.61%** | **81.12%** | **56.30%** | **0.97%** | **0%** |

The Tier A row has an empty station set; its zero concurrent count is definitional, not evidence that no London PM2.5 was observed. Ratified-only screening removes some geographic extremes and temporal availability, so nominal 35 and effective 18.85 concurrent stations should not be conflated.

The historical input window remains **12 hours, t−11 through t inclusive**. Strict availability requires all 12 observed; partial means **1–11 observed** and is reported without adopting an imputation or minimum-partial rule. The [window table](input_window_availability.csv) and [0–12 count distribution](input_window_count_distribution.csv) use station-origin pairs from t≥11:

| Mask | Strict 12/12 | Strict fraction | Partial 1–11 | Partial fraction |
|---|---:|---:|---:|---:|
| All 35 R+P | 859,336 | 70.04% | 71,472 | 5.83% |
| All 35 R only | 780,828 | 63.64% | 68,292 | 5.57% |
| Tier A+B R+P (27) | 702,937 | 74.27% | 54,782 | 5.79% |
| Tier A+B R only (25 R-qualified) | **620,612** | **70.82%** | **51,227** | **5.85%** |

The [horizon-target table](horizon_target_availability.csv) reports each policy's observed-target fraction among all valid t→t+h station-origin pairs and the count with both a strict 12-hour history and observed target. The latter for the **Tier A+B R-only 25-station** sensitivity is:

| Horizon h (hours) | Strict history + observed target station-origin pairs |
|---:|---:|
| 1 | 617,645 |
| 3 | 616,017 |
| 6 | 614,610 |
| 12 | 612,949 |
| 24 | 610,180 |

The same five counts for all 35 R+P are **855,007; 852,767; 850,917; 848,682; 844,946**, reproducing L0B. These masks say nothing about forecasting accuracy or whether meteorological covariates were available at a real forecast origin.

## Spatial feasibility

The [spatial assessment](spatial_feasibility.md) lists all coordinates, types, nearest neighbors and pairwise distances; [pairwise_distances.csv](spatial_pairwise_distances.csv) is the complete 595-pair data table. The all-35 median pairwise distance is **10.13 km** (range **0.60–32.13 km**), and median nearest-neighbor distance is **1.65 km** (maximum **5.85 km**). For the 25 Tier A+B R-qualified candidates, the maximum pairwise distance contracts to **23.68 km**; median nearest-neighbor distance is **1.86 km**. Roadside sites dominate (21/35; 15/25 under this stricter policy), and authority labels cluster (Southwark six). Within Tier A+B, BT4 has a 9.99 km nearest-peer distance under R+P but fails the R-only two-year screen; among the 25 R-qualified peers, BY7 is most isolated at 5.85 km. These distances are diagnostics, not selection thresholds. The L0 API labels CW3's authority Hackney while its site name is Tower Hamlets - Jubilee Park; that discrepancy needs provider confirmation. Four AURN-labelled sites were already reconciled to LAQN physical identities; no known duplicate pair is counted twice among the 35.

This spatial spread can support a *candidate* geographically held-out evaluation design, but does not yet prove a leakage-free spatial split or representativeness across all London site types. No test stations were selected and no pollution outcomes informed station choice.

## Licensing, adjudication and next gate

See [licensing_adjudication.md](licensing_adjudication.md) for separate access, internal-use, derived-publication, raw-redistribution and attribution findings. Local noncommercial academic analysis is not expressly barred by the reviewed passages; **raw redistribution remains unresolved and potentially restricted** by [API terms v1.1 clause 9](https://api.erg.ic.ac.uk/AirQuality/Information/Terms/pdf) despite the [LAQN OGL v2 link](https://www.londonair.org.uk/LondonAir/API/Default.aspx). Publication of non-reconstructive derived scientific results appears distinct from raw release, but its boundary needs provider clarification. No raw PM2.5 observations were committed.

**Supervisor decisions required before L1:** (1) whether Tier A+B's network-supported but incomplete model histories are acceptable for a *qualified*, clearly labelled primary study; (2) whether R-only is the primary observation policy and P retained solely for sensitivity; (3) whether the effective 25-station / 18.85-mean-concurrent network is sufficient to investigate station density without a new arbitrary cutoff; (4) whether the unchanged two-year screen remains appropriate with 25 Tier A+B stations under R-only; and (5) whether to authorize L1 protocol freezing or instead hold L0 for provider instrument/quality answers. The [unresolved evidence list](unresolved_evidence.md) contains exact provider requests.

**Recommendation:** A qualified L1 protocol appears feasible *if* the supervisor accepts Tier B and R-only observations as the provisional primary standard, explicitly records the 25-station R-qualified sensitivity, and requires method/correction provenance checks before L2 primary data engineering. If the primary claim must be “all stations historically certified reference-equivalent,” L0 remains blocked until dated provider records arrive. Neither branch claims an ST-PIGNN advantage or authorizes training. **Stop at L0C for supervisor adjudication.**

Reproduction from repository root (source files are immutable; no network needed for diagnostics):

```sh
python london/scripts/l0c_fetch_sources.py     # idempotent official-document cache; network only if absent
python london/scripts/l0c_diagnostics.py self-test
python london/scripts/l0c_diagnostics.py report
```
