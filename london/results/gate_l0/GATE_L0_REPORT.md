# Gate L0 — London station eligibility, 2026-11-16

## Verdict

**L0 is blocked pending historical instrument and quality evidence. The actual eligible-station count is UNKNOWN, not zero.** The official LAQN API returns 2022–2025 hourly PM2.5 values for 85 distinct PM25 site codes. Exactly **35 sites** meet the historical two-year *coverage* screen of at least 17,520 distinct, nonnegative observed hourly values. This is a coverage candidate count, **not** a count of verified reference/equivalent stations. It must not trigger either side of the supervisor's 30-station decision rule. No model fitting, baseline fitting, partition finalization, or forecasting evaluation occurred.

The 2026-11-16 supervisor amendment removed **30 stations as a hard stopping threshold**; it remains a historical target. The two-year observed-hour requirement remains in force. If later verification finds fewer than 30 qualifying sites, the required next notice is **SUPERVISOR DECISION REQUIRED — FEWER THAN 30 QUALIFYING STATIONS** and the supervisor must decide whether a narrower independent replication is worthwhile. If 30 or more qualify, the result still returns for supervisor review. Neither outcome authorizes L1 or training.

## Recovery and provenance

- Repository `/home/jupyter-1nt23cb058/Capstone`, branch `research/controlled-validation-v5`, starting commit `ca40cea6a247a4549dbccdbac292e03ce00e30d1`. No `london/` workspace, London commit, worker, dataset, or report existed at recovery. Unrelated untracked Bengaluru material was preserved.
- The earlier [M0 audit](../../../results/research_audit_r1/gate_m0_london.md) had an unknown eligibility count. The later [v2i feasibility report](../../../results/second_city_feasibility_v2i.md) found 35 candidates from rounded annual capture percentages, without exact hourly counts or instrument verification. This session independently counted raw hourly responses; its 35 is an exact **nonnegative-hour coverage** result, not an eligibility result.
- [LAQN site/species metadata](https://api.erg.ic.ac.uk/AirQuality/Information/MonitoringSiteSpecies/GroupName=London/Json), [hourly PM2.5 API specification](https://api.erg.ic.ac.uk/AirQuality/help/operations/GetRawDataSitesSpeciesJSON), and 85 [site detail pages](https://www.londonair.org.uk/london/asp/publicdetails.asp?site=BQ9) were acquired. The [API documentation](https://api.erg.ic.ac.uk/AirQuality/Information/Documentation/pdf) says data timestamps are GMT. LAQN's [download help](https://londonair.org.uk/london/asp/dataspecies.asp?help=yes) describes an hourly timestamp as the **start** of the hour. No daylight-saving conversion was applied.
- Saved source responses are immutable local files in ignored `london/data/raw/laqn/`. [source_manifest.csv](source_manifest.csv) records URL, retrieval timestamp, size and SHA-256 for all 394 retained raw files. This includes 98 unused site-year responses fetched by the first, interrupted broad pass. The final required set is complete: 210 of 210 site-years overlapping a provider-listed PM25 operating period, plus metadata and 85 detail pages. Raw responses are excluded from Git.
- Parser: [l0_laqn_inventory.py](../../scripts/l0_laqn_inventory.py). Environment: Python 3.9.7, requests 2.32.5, Beautiful Soup 4.10.0. Starting Git commit above identifies the source state. Local request log: `london/logs/runs/l0_fetch.jsonl` (ignored). The first fetch was interrupted to skip nonoperating years; a second pass completed all required files, and a final idempotent pass returned only cached entries. No required request remained failed or missing.

## Counting rule and station inventory

The [station-year inventory](station_year_inventory.csv) has one row per site and calendar year; [station eligibility table](station_eligibility.csv) has one row per site. The API supplied timestamp and value but no per-hour quality flag in inspected responses. We counted unique GMT hours with finite, nonnegative PM2.5 numbers as **provisional observed-hour coverage**. Blank, nonnumeric and negative values were not counted as valid hours; negative values are separately tallied, not imputed. This conservative handling is explicit because a provider rule for negative readings was not found. There were 8,561 negative numeric rows across all downloaded site-years and zero duplicate timestamps among accepted readings. Counting negative finite numbers as observations would still leave **35** sites above 17,520 hours. A negative or zero coverage decision does not prove an instrument is unsuitable.

| Screen | Sites |
|---|---:|
| PM25 site codes in LAQN metadata | 85 |
| At least 17,520 nonnegative observed hours in 2022–2025 | **35** |
| Below 17,520 hours | 50 |
| Below-threshold sites with some observed hours | 34 |
| Below-threshold sites with zero observed hours | 16 |
| **Verified eligible, with historical reference/equivalence and quality** | **UNKNOWN** |

The 35 coverage candidates have 916,633 nonnegative observed site-hours (922,160 finite numeric hours including 5,527 negative values), with a site median of 27,432 and range 17,535–34,862. Twenty-seven have observations in all four calendar years; eight have observations in three. The shortest candidate, BL0, clears the two-year screen by only 15 nonnegative hours, so source revision could alter its classification. Of the 50 below-threshold sites, 16 have no observations, 15 have observations in one year, 12 in two years, five in three, and two in four; they remain separate in the station table. WM5, WM6 and RB7 are closest to the two-year screen at 17,194, 16,563 and 16,488 nonnegative hours.

| Calendar year | Candidate sites with any observations | Nonnegative observed site-hours | Calendar-hour missing fraction across 35 sites |
|---|---:|---:|---:|
| 2022 | 31 | 215,836 | 29.60% |
| 2023 | 35 | 248,307 | 19.01% |
| 2024 | 34 | 249,888 | 18.72% |
| 2025 | 32 | 202,602 | 33.92% |

The four-year calendar-hour missing fraction is 25.31% across the 35 candidates. These denominators include years or months before a site's listed start and after its listed finish, so they are **calendar coverage**, not equipment uptime. Internal gaps between accepted observations are also substantial: 28 of 35 candidates have at least one gap of 168 hours, and 18 have at least one of 720 hours; the site median maximum internal gap is 805 hours and the largest is 13,967 hours. Annual rows and full-period internal gaps are in the CSVs. This screen does not establish usable coverage for any prospective train/validation/test period. Calendar-year counts are descriptive only; no partition was selected.

## Identity, geography and instrumentation

The 35 candidates span **14 named local authorities** and latitude 51.389287–51.552656, longitude −0.258089–0.184877. Site types are 21 Roadside, eight Urban Background, two Suburban, two Industrial and two Kerbside. Their authority counts are Southwark 6; Bexley, Brent and Greenwich 4 each; Westminster, Lewisham and Newham 3 each; Camden 2; Bromley, Croydon, Hackney, Lambeth, Sutton and Tower Hamlets 1 each. This is uneven London coverage and cannot by itself support a geographically isolated station split. There is no pair of coverage candidates with reported coordinates within 200 m. The metadata contain exact-coordinate historical/replacement code pairs BX9/BQ9 and KC1/KF1; only BQ9 passes the coverage screen. These identity pairs need provider confirmation before future site selection.

The [site-details inventory](site_details_inventory.csv) records the **current webpage label**, not historical instrument settings. Among the 35 candidates, pages show 14 FDAS, 10 BAMH and eight FDMS; three pages leave the PM2.5 method blank (UNKNOWN). QA/QC labels are 28 LAQN, four AURN, two LAQN/TFL and one AQE/LAQN. The acquired series uses LAQN species code **PM25**; separate **FINE** non-reference-equivalent readings were not counted. [Defra's approved-method list](https://uk-air.defra.gov.uk/networks/monitoring-methods?view=mcerts-scheme) includes specified BAM and FDMS instruments and Fidas **conditional on Method 11 and PM2.5 correction**. The [2022 LAQN summary](https://www.londonair.org.uk/london/reports/2022_LAQN_Report.pdf) says its Fidas results were divided by 1.06 and marks non-equivalent instruments separately, but that report alone does not establish each candidate's method and correction for the full 2022–2025 interval. The current site-page labels likewise do not establish exact model, correction, or effective dates for every historical value. [LAQN's ratification explanation](https://londonair.org.uk/london/asp/datasite.asp?info=rati) says values can change until final checks. Because the acquired API records carry no explicit quality/ratification flag, historical reference-grade equivalence and valid-hour quality remain UNKNOWN for all coverage candidates.

[Defra describes the Automatic London Network](https://uk-air.defra.gov.uk/networks/network-info?view=aln) as an AURN subset also in LAQN. We therefore counted only LAQN site codes and did **not** add AURN totals. A Defra-to-LAQN station crosswalk and any AURN-only additions would need direct site identifiers and hourly QA evidence before changing the count.

## Adjacent L0 feasibility checks

- **Meteorology and forecast origin:** [ERA5 hourly single-level data](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels-timeseries?tab=overview) offer 10 m wind components and other variables on a 0.25° grid, with nearest-grid-point time-series access and CC-BY terms. No London wind files or grid assignments were acquired in L0. The reanalysis page describes delayed, revised historical analysis; it does not prove a value was available at a past forecast origin. Forecast-origin weather information, release times and PM2.5 ingestion latency remain **UNKNOWN**. No wind-direction convention or station-to-grid alignment was frozen.
- **Emissions:** [LAEI 2022](https://data.london.gov.uk/dataset/london-atmospheric-emissions-inventory-laei-2022-2lg5g) provides versioned annual PM2.5 tonnes/year at 1 km and road-link estimates, with 2025 inventory projections and OGL v3. It does not supply measured, time-aligned hourly source rate Q. Hourly temporal allocation, units, source height/area and uncertainty would require a later approved protocol; no Q was constructed.
- **Licensing:** The [LAQN API landing page](https://www.londonair.org.uk/LondonAir/API/Default.aspx) points to Open Government Licence terms, but the linked [API terms PDF](https://api.erg.ic.ac.uk/AirQuality/Information/Terms/pdf), version 1.1, says API data must not be made available to third parties. The exact dataset reuse and redistribution position is therefore **unresolved**. Raw records remain local and uncommitted. Defra ALN/AURN and LAEI source terms must be documented for any future combined release.

## Blocker and bounded recovery

L0 cannot certify an eligible station count from the acquired data. The bounded next step is a **data-only provider crosswalk** for the 35 coverage candidates: obtain PM25 instrument model and effective dates during 2022–2025, Fidas Method 11/correction status where relevant, and explicit per-hour or period ratification/invalidity evidence; clarify LAQN API redistribution terms; cross-check the four AURN-labelled candidates against Defra identities and QA records. Recompute the table without changing the two-year rule. If those records are unavailable, report an eligibility interval and ask the supervisor whether this evidence is sufficient to decide on a narrower replication. Do not treat UNKNOWN as a failed station or silently promote it to eligible.

Exact recovery commands from repository root:

```sh
git branch --show-current
git rev-parse HEAD
git status --short
python london/scripts/l0_laqn_inventory.py fetch --workers 4
python london/scripts/l0_laqn_inventory.py fetch-details --workers 4
python london/scripts/l0_laqn_inventory.py report
```

The fetch commands are idempotent and use saved raw responses; network access is needed only for missing files. No JupyterHub process is assumed to survive restart. See [RESUME.md](../../logs/RESUME.md) and [ACTIONS.md](../../logs/ACTIONS.md).
