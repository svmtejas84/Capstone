# ST-PIGNN-London-Full — D4 meteorology status

## 2026-11-27 continuous terminal watcher prepared, not launched

`london/scripts/d4_cds_watch.py` is a user-run wrapper around the existing one-cycle D4 workflow. It has live `tqdm` bars for 48 raw months, 48 processed months, each 2021–2024 year, four integrated years, current cycle/download bytes and time until the next CDS check. It writes local-cycle output under `london/logs/runs/d4_cds_watch/`, retains the persistent provider ledger, enforces one local watcher, and checks CDS no more often than once per 300 seconds by default. It stops on unresolved/failed/expired jobs and after repeated local errors. An interrupted local GRIB download resumes against its saved provider ID; a submission whose outcome is uncertain is not repeated automatically. The command to start and the exact recovery procedure are at the top of `london/logs/RESUME.md`.

This development turn made **no authenticated CDS call and did not launch the watcher**. Local progress remains 14/48 raw and processed weather months, with the 2021 integrated view present. March–May 2022 were QUEUED at the last saved provider check; their current remote state will be learned when the user starts the watcher. The 2021–2024 D4-v2 view remains partial, and ERA5 remains retrospective.

## 2026-11-27 authenticated recovery and partial integration

The user confirmed the CDS token had been rotated. An official authentication check succeeded without printing the credential. The three saved provider jobs from 25 November were all `successful` and were downloaded **by their existing IDs**, with no duplicate submissions. Native ecCodes validation checked every requested UTC hour, all six source fields and units, 0.25° grid consistency, physical ranges and all 158 catalogued site coordinates before immutable raw promotion.

| Source partition | Exact London raw path | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| 15 Jan 2022 sample (previously saved) | `data/raw/meteorology/reanalysis/cds_era5_single_levels/sample/sample_20220115.grib` | 20,736 | `5ced1297e8dd573d9b8be24051f36633582d34105dddf193f1bf6da0e780088a` |
| 15 Jul 2023 sample | `data/raw/meteorology/reanalysis/cds_era5_single_levels/sample/sample_20230715.grib` | 20,736 | `6d19dc5c29f822da584f782291a1ca7843a20512a755e54f576e387e0a435b1a` |
| Jan 2022 month | `data/raw/meteorology/reanalysis/cds_era5_single_levels/year=2022/era5_202201.grib` | 642,816 | `6901a4b3ccdc14d7a44aa04fe8975b9b33125b7712bcd70cb8453b3f9a775752` |
| 2021 annual | `data/raw/meteorology/reanalysis/cds_era5_single_levels/annual/era5_2021.grib` | 7,568,640 | `18b8935cca6e43f16210603c1129e2bc1eab4862a45c650875137b645b2d81b4` |

Both seasonal samples passed the source cross-check. The six fields are native u/v 10 m wind (m/s), 2 m temperature/dew point (K), surface pressure (Pa) and one-hour total precipitation (m); derived speed, meteorological wind-FROM bearing, Magnus relative humidity and precipitation mm are separately labelled. All source values are **retrospective ERA5**, with no historical operational issue timestamp.

The complete 2021 annual GRIB produced **12 monthly processed Parquet partitions** under `data/processed/meteorology/reanalysis/cds_era5_single_levels/year=2021/month=MM/`; January 2022 produced one partition under `year=2022/month=01/`. The 13 processed months contain **1,501,632 station-hours** (158 source codes × 9,504 UTC hours), with every requested weather field present at every key. The native file-reader avoids synthetic Hive `year`/`month` columns when loading files inside partition folders; the first integration attempt stopped before writing output, this reader was corrected, and its regression test passes.

A **new 2021 retrospective integrated view** was written at `data/processed/integrated/retrospective_station_hour_d4/year=2021/london_retrospective_d4_2021.parquet`, SHA-256 `c7fa2b88ecf38e91da27e70112bdf7a35cb61015dec42d0734a978fe565e6d86`, **1,384,080 station-hour rows**. Integration asserted that every pre-existing pollutant, QA, station, DSM and prior-weather column was unchanged. For the provisional 25-code network, ERA5 weather covers **219,000/219,000 site-hours** in 2021; PM2.5 observed and ratified intersections are both **147,324 site-hours**. There are zero missing ERA5 hours and zero weather gap hours in this 2021 view. `d4_monthly_weather_coverage.csv`, `d4_25_station_coverage.csv` and `d4_file_manifest.csv` record source rules, file hashes and availability. The D1–D3 v1 view remains unchanged.

The four-year D4-v2 is **PARTIAL**: January 2022 weather is processed but no full 2022 integrated year exists; 2023–2024 full weather has not been acquired. Three distinct monthly jobs were submitted after the sample gate, within a three-job cap: February 2022 `441185b7-800d-424b-a24d-b0034331bf49` is RUNNING; March `9527b90f-0929-4a12-b7f5-e8092c7ffc69` and April `4900acbe-d49b-4b95-b39b-c1c3e5f09896` are QUEUED at the latest check. Their IDs and exact request parameters are persisted in `cds_request_ledger.csv`; none was resubmitted. Further acquisition waits for a free queue slot. No final 2021–2024 dataset version is claimed, and no model work occurred.

**Continuation after that check:** February 2022 completed, was saved at `data/raw/meteorology/reanalysis/cds_era5_single_levels/year=2022/era5_202202.grib` (580,608 bytes; SHA-256 `acf0a2e38f90f29defd029c70dea43b94bab766ecbdb45a02bdebdc7129a1878`), and produced processed `year=2022/month=02/era5_station_hour_202202.parquet` (106,176 station-hours; SHA-256 `2316cbf35c045105f94af8870181c8fbd887633af8c921c19a2e6005d8963093`). May 2022 was then submitted as provider ID `ebd6eeed-9d7e-4752-b4fd-eb210c6a7021`. The latest bounded check has **March, April and May QUEUED**; the three-job cap is full. Across 2021 and January–February 2022, 14 processed months provide **1,607,808** complete station-hours. The 2021 integrated view remains the only new D4 integrated year; 2022 is still partial. Source/processed hashes and exact mask counts are in the refreshed D4 CSV manifests.

Reproduction environment: Python 3.9.7, `cdsapi` 0.7.7, ecCodes Python 2.50.1, pandas 2.3.3, PyArrow 21.0.0 and NumPy 2.0.2. The restartable one-cycle command is `PYTHONPATH=london/.deps python london/scripts/d4_cds_resume_once.py`; it exits after syncing saved IDs, downloading completed files, processing available months, auditing hashes and submitting at most one new distinct month if the queue has room. `--no-submit` performs recovery/processing only. It does not rely on tmux or surviving JupyterHub processes.

## 2026-11-25 dashboard reconciliation and credential hold

The user supplied four CDS dashboard entries. `dashboard_reconciliation_20261125.csv` maps them to the saved D4 requests without any authenticated API call. The dashboard's displayed timezone was not stated, but **Asia/Kolkata (+05:30) is strongly inferred** because the three Accepted timestamps match the provider-created UTC seconds already stored in the ledger.

| Dashboard time | Dashboard state | Local D4 request | Provider ID / evidence |
| --- | --- | --- | --- |
| 9:37:42 PM | Successful | 15 January 2022 one-day sample | Provider ID not saved; 20.74 KB dashboard size matches immutable 20,736-byte GRIB, SHA-256 `5ced1297e8dd573d9b8be24051f36633582d34105dddf193f1bf6da0e780088a` |
| 9:43:53 PM | Accepted | 15 July 2023 one-day sample | `bd8fa45d-1b55-4042-961e-415026f09950` |
| 10:00:20 PM | Accepted | 2021 annual pilot | `e7a4c048-b2ed-46a8-a94b-6a000aa50017` |
| 10:59:33 PM | Accepted | January 2022 monthly pilot | `2b739282-a2df-4270-a4da-5792196b6061` |

None of the three Accepted jobs was reported failed, expired or successful. No duplicate job was submitted or cancelled. The January sample remains the **only downloaded CDS file**. No 2021–2024 annual/monthly source partition has returned, so there is no processed CDS weather file or D4-v2 integrated dataset; D1–D3 v1 remains unchanged. The request ledger retains provider IDs, exact request parameters and previously observed official `QUEUED` states; the user dashboard independently confirms the Accepted states. This is a provider queue dependency, not a local-data corruption finding.

The user now requires rotation of the earlier exposed CDS credential **before further authenticated API use**. The private `~/.cdsapirc` file is mode 0600 but still has its pre-rotation modification time. The D4 recovery and submission scripts now enforce a rotation-time preflight before constructing an authenticated client. No CDS API call was made during this continuation. After the owner rotates the token and updates the private file, run `auth-check`, then `sync`, then `download` using `london/scripts/d4_cds_recover.py`. The tools print no credential and download only successful jobs by saved ID. Further polling should be infrequent while the jobs remain Accepted.

## 2026-11-25 bounded full-span request continuation

The supervisor requested acquisition of the full **2021–2024** London ERA5 span using the saved API template. After confirming the two earlier jobs remained queued, one distinct **January 2022 monthly pilot** was submitted from the original monthly plan and accepted by CDS. Its provider ID is `2b739282-a2df-4270-a4da-5792196b6061`. The previously submitted 15 July 2023 sample (`bd8fa45d-1b55-4042-961e-415026f09950`) and 2021 annual pilot (`e7a4c048-b2ed-46a8-a94b-6a000aa50017`) also remain queued. All three IDs and statuses are recorded in `cds_request_ledger.csv` and the original request manifests. **No returned file exists for any of the three.**

The monthly pilot is the only new request in this continuation. The submission script enforces a maximum of three queued/running account jobs and refuses unknown, duplicate or completed-but-undownloaded work. The initial validated January 2022 sample permits only this first full-month pilot; further months require the July seasonal sample to finish validation. This bounds the acquisition while CDS is congested and preserves the ability to resume without duplicate jobs. The 1 GiB source-transfer cap and London geographic/variable template are unchanged.

As of this check, **2021–2024 acquisition remains incomplete**: the only downloaded CDS source is the earlier 15 January 2022 one-day GRIB sample. There are no new processed ERA5 station-hour files and no D4-v2 integrated dataset. The existing D1–D3 v1 pollutant/weather/DSM integration remains unchanged. Sixteen relevant D4 tests pass, including a guard against a fourth outstanding CDS job. The next action is to poll saved IDs, download successful jobs by ID, validate native GRIB contents, and submit the next monthly partition only when the queue and two-sample gates permit it. ERA5 remains retrospective.

## 2026-11-25 CDS job recovery — provider queue confirmed

On branch `research/controlled-validation-v5` at starting commit `fe4a8a47715b1449ef8df07fef47120887ff7d25`, the latest supervisor direction authorized continuing with the existing private CDS configuration. The official client authentication check succeeded without displaying or logging the credential. No token was copied into the repository. A read-only account job scan matched the two exact saved ERA5 requests and recovered their provider IDs. Both report CDS status `accepted`, classified here as **QUEUED**:

| Planned request | Provider request ID | Submitted UTC | Latest observed status |
| --- | --- | --- | --- |
| 15 July **2023** sample | `bd8fa45d-1b55-4042-961e-415026f09950` | 2026-11-25 16:13:53 | QUEUED |
| 2021 annual pilot | `e7a4c048-b2ed-46a8-a94b-6a000aa50017` | 2026-11-25 16:30:20 | QUEUED |

The prompt's July 2022 date conflicts with the immutable saved request plan; **July 2023** is the actual submitted request. The account has not reported either job running, completed, failed or expired. The `cds_request_ledger.csv` now stores both provider IDs, submission times and observed statuses; the latest bounded check at **17:23:43 UTC** still found both queued. The original source manifests were synchronized to `QUEUED`, and the prior fetch script now refuses duplicate submissions for queued/provider-ID requests. No new request was submitted and no additional GRIB was downloaded. The previously validated 15 January 2022 raw sample remains the sole CDS file; its SHA-256 is unchanged. No processed CDS weather partition or D4-v2 integrated dataset exists, and the four D1–D3 v1 integrated hashes remain unchanged. **Fifteen relevant D4 tests pass.**

This is a **confirmed external provider queue blocker** for further D4 acquisition. The recovery path is to poll the two saved IDs with `PYTHONPATH=london/.deps python london/scripts/d4_cds_recover.py sync`, then run `... d4_cds_recover.py download` only after a job is `COMPLETED`. The latter validates native GRIB units, every requested UTC hour, six fields, grid consistency and London coordinate coverage before saving an immutable raw file. No duplicate request should be submitted while either provider job remains queued or running. New monthly requests are gated by both sample validations, the 1 GiB raw budget and the one-outstanding-request rule. ERA5 is retrospective reanalysis, not a historical operational forecast archive.

## 2026-11-25 request-recovery continuation — credential rotation prerequisite

Recovery started on branch `research/controlled-validation-v5` at commit `b4013afe5b44e147afe063daa09d1e494c281590`, with a clean London worktree, about 90 GiB free disk and the immutable January 2022 GRIB sample still matching its SHA-256 manifest. **No authenticated CDS request was made in this continuation.** The private `~/.cdsapirc` file has mode 0600 but its modification time predates the prior D4 commit, so rotation of the previously exposed credential cannot yet be verified. The account owner has been asked to rotate it privately; no token was printed, logged, copied into code or committed.

The saved seasonal request is **15 July 2023**, whereas the latest supervisor prompt calls it July 2022. The exact saved source request governs recovery. The previous client recorded no provider request IDs. Thus the July sample and 2021 annual pilot are **SUBMITTED, SERVER STATUS UNKNOWN**; neither may be labelled queued, running, completed, failed or expired from local timeout alone. The new `cds_request_ledger.csv` has 51 planned/prior entries: 1 saved January sample, 2 submitted-unknown prior jobs, 12 deferred 2021 monthly fallbacks and 36 planned 2022–2024 monthly partitions. No additional meteorological raw file or D4-v2 integrated view was created.

The [official ECMWF datastores client documentation](https://ecmwf.github.io/ecmwf-datastores-client/_api/datastores/Client.html) supports read-only `get_jobs`, `get_remote` and `get_results` by provider request ID. New London-only scripts first authenticate without echoing the token, list a bounded set of recent account jobs, match dataset and exact request parameters, persist provider IDs and observed statuses, then download only confirmed successful jobs into immutable London raw paths. They do not resubmit during recovery. A separate one-request-at-a-time monthly submitter refuses new work while submitted or completed jobs are unresolved. The native GRIB validator requires the six fields, original units, every planned UTC hour, consistent 0.25° grid and station coverage before a recovered source is marked saved. Offline and real-sample tests currently pass **14/14**.

After credential rotation, the next commands are:

```sh
PYTHONPATH=london/.deps python london/scripts/d4_cds_recover.py auth-check
PYTHONPATH=london/.deps python london/scripts/d4_cds_recover.py sync
PYTHONPATH=london/.deps python london/scripts/d4_cds_recover.py download
```

Only after the July sample is recovered and both samples pass `d4_cds_validate.py` should any new monthly partition be submitted with `d4_cds_submit.py <plan_id>`. If the 2021 annual pilot succeeds, its raw source will cover 2021; if provider evidence confirms failure or expiry, the ledger enables 2021 monthly fallbacks. ERA5 remains retrospective, and no forecasting work is authorized. The earlier D4 entries below remain historical evidence.

## 2026-11-25 authenticated continuation — CDS transfer pending

The user configured a private CDS token, and the official one-day **15 January 2022** ERA5 single-levels request completed. The immutable raw GRIB is `london/data/raw/meteorology/reanalysis/cds_era5_single_levels/sample/sample_20220115.grib`, **20,736 bytes**, SHA-256 `5ced1297e8dd573d9b8be24051f36633582d34105dddf193f1bf6da0e780088a`. Native ecCodes inspection verifies 24 UTC valid hours × six requested fields, source units K/Pa/m/m s⁻¹, a 0.25° regular grid (3 latitudes × 6 longitudes) and all 158 catalogued coordinates inside that grid. Maximum nearest-grid-point distance is 15.778 km. Bilinear interpolation and weather derivations produced 3,792 sample station-hours; no sample-derived dataset was used for forecasting. The provider's one-hour total-precipitation accumulation is aligned to the hour ending at the valid UTC time. The source API manifest records the file and hash.

The second planned **15 July 2023** one-day request and a bounded **2021 annual pilot** were submitted. Their local client waits were interrupted after approximately 30 minutes with no returned file. Their server-side status is unknown and must be checked in CDS **My Requests** before resubmission; the request manifests mark them `SUBMITTED_PENDING` and retain the exact request parameters. No complete annual ERA5 file, processed CDS weather partition, or D4-v2 integrated view exists yet. The January sample was separately marked `PASS_INITIAL` in `sample_validation.json`; this permits only the 2021 pilot. Both samples must validate before another annual or monthly request. The alternative four-annual-request plan is `cds_era5_annual_request_plan.csv`; it preserves the original 48-month plan and would write raw annual GRIB under `london/data/raw/meteorology/reanalysis/cds_era5_single_levels/annual/`, monthly processed station-hour Parquet under `london/data/processed/meteorology/reanalysis/cds_era5_single_levels/`, and a new integrated version under `london/data/processed/integrated/retrospective_station_hour_d4/`.

At 15:55 UTC on 25 November 2026, the [official CDS live dashboard](https://cds.climate.copernicus.eu/live) reported **11,768 queued requests** and 4,401 waiting users. This is a provider queue limitation, not a missing-variable or authentication finding. No further requests were submitted. The full 2021–2024 source is **not complete**. Existing D1–D3 v1 partitions remain unchanged; the strict operational track remains blocked. The processor uses native ecCodes rather than GDAL's misleading GRIB temperature-unit tag observed in this environment. The eight D4 processor/math tests pass, the real January sample passes the 158 × 24 decoding check, and a read-only 3,792-key sample join to the existing 2022 integrated view preserved all PM2.5 values and QA flags.

After checking the two submitted jobs in CDS **My Requests**, retrieve their results when available. If they have failed or expired, use the exact idempotent local commands below; identical requests should not be resubmitted merely because the local client wait was interrupted:

```sh
PYTHONPATH=london/.deps python london/scripts/d4_cds_fetch.py sample_20230715
PYTHONPATH=london/.deps python london/scripts/d4_cds_fetch.py era5_2021_annual --manifest london/results/d4_meteorology/cds_era5_annual_request_plan.csv
PYTHONPATH=london/.deps python london/scripts/d4_cds_validate.py
PYTHONPATH=london/.deps python london/scripts/d4_cds_run_annual.py
PYTHONPATH=london/.deps python london/scripts/d4_cds_finalize.py
```

`d4_cds_run_annual.py` is restartable; it skips an already integrated year and refuses source hash changes. No command in this addendum trains or scores a model. The prior 21 November access-blocked report below remains as an historical record of the state before authentication.

**Gate status: BLOCKED AT CDS SAMPLE; no new ERA5 data or integrated dataset was created.** This is an access and validation stop, not a finding that ERA5 lacks the requested fields. D4 began on branch `research/controlled-validation-v5` at commit `f0777ae1022cd2f8d442af7648872afadbfc074a` with a clean London subtree, about 90 GiB free disk and 121 GiB available RAM. No Bengaluru file, prior raw archive, processed pollutant table, or D1–D3 integrated partition was changed. A full read-only source audit found **6,262 historical/preserved** and **5,148 D1–D3** file hashes OK, with zero mismatches. The audit's timestamp-only change to the prior D1–D3 JSON summary was restored; this report records the new check.

## Official source, access and licence

The intended source is [CDS ERA5 hourly single levels](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels?tab=download), dataset key `reanalysis-era5-single-levels`, hourly, retrospective reanalysis. The official selector lists 10 m u and v wind, 2 m temperature and dew point, surface pressure and total precipitation. The CDS page offers GRIB and an experimental NetCDF4 choice and identifies a CC BY licence. The [CDS API instructions](https://cds.climate.copernicus.eu/en/how-to-api) require a registered personal access token in `~/.cdsapirc`, a Python CDS client, **and manual acceptance of this dataset's terms** before retrieval. The [Copernicus product licence](https://cds.climate.copernicus.eu/licences/licence-to-use-copernicus-products) is free of charge and requires attribution for public communication. No CDS credential file, CDS token environment variable or `cdsapi` client was present in this workspace, and dataset-term acceptance could not be verified. No authenticated sample was attempted; no access control was bypassed.

## Bounded acquisition plan, not an executed request

`cds_era5_request_plan.csv` records **two one-day samples** (15 January 2022 and 15 July 2023) and **48 monthly requests** for 2021–2024, one month at a time. The proposed request uses `product_type=reanalysis`, the six source variables above, all 24 UTC hours, `data_format=grib`, `download_format=unarchived`, and area **[N 51.85°, W −0.75°, S 51.15°, E 0.50°]**. This covers all 158 catalogued LAQN site coordinates, whose extrema are 51.35866–51.66864°N and −0.460826–0.205461°E, with approximately a 20 km edge buffer. The official ERA5 atmospheric grid is about **0.25°**; actual cropped grid coordinates and station-to-grid distances must be read from the sample, not inferred from the request box.

At an upper-envelope 35 grid cells, 35,064 hours and six fields, raw float32 values would occupy about **29.5 MB**. A fivefold planning allowance is **147.3 MB**, with a proposed **1 GiB stop cap** for the entire transfer. These are sizing estimates, not measured CDS transfer sizes; GRIB packing, metadata and provider-side expansion could differ. The 90 GiB local disk is ample for this estimate, but resource approval for full transfer is conditional on a real sample's byte count and queue behaviour. The request syntax itself is a candidate until CDS confirms it on the sample. The plan and exact target paths are generated by `london/scripts/d4_era5_plan.py`; it performs no download.

**Planned raw destination:** `london/data/raw/meteorology/reanalysis/cds_era5_single_levels/sample/` and `year=YYYY/`. **Planned processed destination:** `london/data/processed/meteorology/reanalysis/cds_era5_single_levels/`. **Planned new integrated view:** `london/data/processed/integrated/retrospective_station_hour_d4/`. None exists as a downloaded or processed CDS dataset. Existing LAQN weather and partial Open-Meteo ERA5-Land files remain separately stored under their original D1–D3 source directories. `dataset_status.csv` marks the old version unchanged and D4-v2 not created.

## Processing rules awaiting a real sample

An accepted sample must establish GRIB message variables, source units, UTC valid times, spatial grid, any analysis/forecast step metadata, missing values, physical ranges, and SHA-256 before a monthly job starts. Proposed derived wind speed is `sqrt(u²+v²)` and meteorological wind **FROM** bearing is `(atan2(−u,−v)·180/π+360) mod 360`; transport TO is FROM+180° modulo 360. Calm wind has undefined direction. A proposed Magnus over-water humidity calculation uses 2 m temperature and dew point in K, with no clipping. These functions and cardinal-direction tests are in `d4_weather_math.py` and `test_d4_weather_math.py`; no derived weather observation has been emitted. Unit and convention checks remain sample gates.

ECMWF [ERA5 time documentation](https://confluence.ecmwf.int/pages/viewpage.action?pageId=348786747) distinguishes instantaneous fields from total precipitation accumulated over the hour **ending** at the validity time; the 00 UTC accumulation belongs partly to the preceding date. The sample processor must preserve that interval explicitly. ERA5 is retrospective reanalysis and cannot be labelled an historical operational forecast. The strict operational London track remains blocked independently by missing LAQN first-publication/version records and unverified issued-weather availability.

## Retained 25-code weather coverage (no D4 ERA5)

`existing_25_station_weather_coverage.csv` is a mask-only audit of the unchanged D1–D3 integrated view for the provisional L0C 25 Tier A+B/R-screen source codes. Counts below are observed **site-hours**, not distinct physical monitoring locations or operationally available inputs. The full CSV reports each source variable, sites with any observations, joint PM25 observed and R hours, and longest network/site missing runs.

| Year | LAQN WSPD | LAQN WDIR | LAQN speed+direction | LAQN TMP | LAQN RHUM | LAQN BP | LAQN RAIN | ERA5-Land TMP/RH/dew each | CDS ERA5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 2021 | 25,477 | 32,240 | 25,391 | 8,662 | 5,887 | 0 | 8,658 | 61,320 | not acquired |
| 2022 | 15,212 | 15,211 | 15,211 | 5,699 | 1 | 0 | 5,261 | 0 | not acquired |
| 2023 | 14,964 | 14,966 | 14,964 | 8,588 | 1 | 0 | 8,588 | 0 | not acquired |
| 2024 | 16,577 | 16,573 | 16,573 | 7,882 | 5 | 0 | 4,976 | 0 | not acquired |

LAQN WSPD appears at **4, 4, 2 and 3** of the 25 source codes in 2021–2024; no primary-code site reports BP in those years. Joint PM25 and LAQN wind speed is **5,565 / 10,255 / 14,919 / 13,962** site-hours; joint PM25 and ERA5-Land temperature is **51,530 / 0 / 0 / 0**. The 2021 ERA5-Land temperature/RH/dew spans seven of the 25 site coordinates; its wind, pressure and rain fields are null. All LAQN numeric weather in the retained archive is flagged P, with unknown historical first-publication times. Some measuring-site weather gaps run thousands of hours; see the CSV for exact year/source-variable gaps. These limits explain why the existing view is partial.

## D4 disposition and exact recovery

No D4 raw files, processed weather Parquet or v2 integrated partitions were written: **D4 raw bytes 0; D4 processed bytes 0**. The D4 report/plan/coverage metadata occupy about 81 KB. The existing v1 dataset remains at `london/data/processed/integrated/retrospective_station_hour/year=YYYY/london_retrospective_YYYY.parquet`, with version metadata at `london/data/processed/candidate_datasets/London-Retrospective/manifest.json` (SHA-256 `e647ef1a0473faca8424df46637bd16876327cffb84063800d7ae537a62c6d3f`). Its source-manifest hashes and processing commit still match. The four unchanged partition SHA-256 digests are:

| Year | SHA-256 |
| --- | --- |
| 2021 | `3452a6e34a4a1330122cbdded2629eb37c523d224276d91ff9d9f044102dc404` |
| 2022 | `216bdc90a78b657fb0d441dd65890b90d67f571770796880d84837db0cd9acfd` |
| 2023 | `7850112b9705dbda41507e9a9b6fbfdcebdf68b56dc583b2f5db0672d2640052` |
| 2024 | `886be64dabdf8ab2166c21683a1dd6c5f111db6ad9d45fcf0df9ec410c0954ae` |

No pollutant values were rewritten; no forward fill, imputation, model tensor, split, training or forecast evaluation was performed.

To resume D4, an authorised CDS user must sign in, accept the ERA5 single-levels terms, and place their token in their private `~/.cdsapirc` **without sending it in chat or Git**. Then install `cdsapi>=0.7.7` in an isolated local environment, run `python london/scripts/d4_era5_plan.py`, request only the two planned sample days, and inspect the returned files. Proceed to month partitions only after sample validation and measured size confirm the 1 GiB cap. Any different request fields, format or geographic area should be recorded as a new plan version. Integration must produce a new dataset version and a full 2021–2024 source-specific coverage/hash audit; D1–D3 v1 must remain untouched. These steps are a recovery plan, not a claim that acquisition or integration succeeded.
