# London one-command update pipeline — 2026-12-06

`london/update.sh` pulls new LAQN (25 stations, PM25/PM10/NO2/FINE, 2021→now) and ERA5 (missing published months) from the checkpoint in `data/pipeline/state.json`, then rebuilds the cleaned dataset `data/processed/cleaned/london_pm25/`. Details and the cleaning rules (candidates, editable in `pipeline/config.json`) are in `pipeline/README.md`. First run: 147 station-years pulled (74 final, 73 open because current-year or provisional), matching the archive exactly for 2022 and 2024. ERA5 jobs for 2025 (`2dfdd0c1…`) and Jan–Oct 2026 (`677e15e7…`) are queued; run `london/update.sh --watch` or rerun later to collect them. 2026 PM2.5 is still mostly provisional, so only ~3% is valid under the R-only rule.

---

# London D4 complete — 2026-12-06

ERA5 2021–2024 acquisition finished on 2026-12-05 22:15 UTC: 48/48 months saved and processed, 4/4 integrated years, final manifest `data/processed/candidate_datasets/London-Retrospective-D4-v2/manifest.json`. The watcher exited normally. All 28 D4 tests pass. The CPU dry run (`scripts/dryrun_graph_tensor.py`) builds a finite `[T,25,16]` tensor for every year with 100% ERA5 coverage. Only 2021 lacks PM2.5 at BQ7/BX2/CW3/LB4 (BQ7/BX2 derivable from Fidas FINE/1.06, see `scripts/derive_pm25_from_fidas_fine.py`). No splits, training or evaluation is authorized; the next step is the supervisor decision register `docs/UNRESOLVED_L1B_DECISIONS.md`.

---

# London D4 expired-results recovery and annual switch — 2026-12-05

A read-only CDS sync showed the May, June and July 2022 monthly jobs (`ebd6eeed…`, `93991b97…`, `f100f3fe…`) finished on 27–28 Nov, but their results had **expired** by 5 Dec because no watcher was running. The downloader now records such jobs as `RESULTS_EXPIRED` (keeping the provider ID) instead of crashing. With Tejas's approval the remaining span moved to **annual requests**: `era5_2022_annual`, `era5_2023_annual` and `era5_2024_annual` are now in the ledger, and every unsaved month of those years is `DEFERRED_ANNUAL` until its year is saved (then `COVERED_BY_ANNUAL`; on a confirmed annual failure they fall back to `PLANNED`). Saved Jan–Apr 2022 monthly sources are untouched; `process_annual` refuses to continue if the annual decode disagrees with an already-processed month. The cycle now waits while jobs are queued instead of stopping when no month is left to submit.

The watcher was started detached on 2026-12-05 07:27 UTC (`setsid nohup`, stdout in `logs/runs/d4_cds_watch/watcher_stdout_20261205.log`). `era5_2022_annual` was accepted as `58a9312f-294c-4568-a870-509f6ece3d65`; 2023 and 2024 are submitted on the following 5-minute cycles. **Keep the watcher running until the final manifest exists**: CDS purges finished results within days. To check or restart (from repository root):

```sh
pgrep -af d4_cds_watch
cat london/logs/runs/d4_cds_watch/phase.json
PYTHONPATH=london/.deps python -u london/scripts/d4_cds_watch.py --poll-seconds 300
```

No model work or split selection is authorized.

---

# London D4 continuous acquisition watcher — 2026-11-27

The user requested a terminal-run continuous downloader with live `tqdm` progress and explicitly instructed Codex **not to launch it**. `scripts/d4_cds_watch.py` was created but not run. It executes the existing restartable `d4_cds_resume_once.py` one cycle at a time, waits 300 seconds by default between CDS checks, and displays aggregate acquired/processed months, per-year weather months, integrated years, active phase/download bytes, and next-check countdown. A nonblocking lock prevents two watcher instances. Its local-cycle logs and phase file are under ignored `logs/runs/d4_cds_watch/`; provider IDs and source hashes remain in `results/d4_meteorology/cds_request_ledger.csv` and existing manifests. Interrupted partial downloads are validated or retried against the *same* provider request ID. Before a network submission, the ledger now records `SUBMITTING`; an uncertain outcome is held for provider reconciliation, never silently resubmitted. Terminal FAILED/EXPIRED/UNKNOWN jobs stop the watcher for review.

**Run manually from repository root in a Jupyter terminal:**

```sh
PYTHONPATH=london/.deps python -u london/scripts/d4_cds_watch.py --poll-seconds 300
```

Ctrl-C stops the local watcher; rerun the same command to continue. The current *local* ledger and files show 14/48 raw months, 14/48 processed months, 2021 integrated (1/4 years), and March–May 2022 queued (3 outstanding). No CDS request was polled or submitted in this watcher-development turn; those remote states are the last saved observations. The watcher uses the existing three-job and 1 GiB caps. ERA5 remains retrospective. No model work or split selection occurred.

---

# London D4 authenticated recovery and partial integration — 2026-11-27

Starting branch `research/controlled-validation-v5`, commit `6c0efa46e3492472ae592d3e6301595dd19813ac`, London subtree clean. The user confirmed the CDS token rotation; the official authentication check succeeded without displaying the credential. The previously saved 15 July 2023 sample, 2021 annual pilot and January 2022 month were all successful and downloaded **by provider ID**. Native ecCodes source validation, exact UTC-hour checks, grid/units/station-extent checks and SHA-256 verification passed. The original January 2022 sample remains unchanged. Raw CDS source paths and hashes are in `results/d4_meteorology/cds_request_ledger.csv`, `d4_file_manifest.csv` and the top of `D4_REPORT.md`; all raw files stay under `data/raw/meteorology/reanalysis/cds_era5_single_levels/`.

Both seasonal source samples pass. A complete **2021** ERA5 annual source produced 12 processed monthly station-hour Parquet files under `data/processed/meteorology/reanalysis/cds_era5_single_levels/year=2021/month=MM/` and a new 2021 integrated retrospective view at `data/processed/integrated/retrospective_station_hour_d4/year=2021/london_retrospective_d4_2021.parquet` (1,384,080 rows, SHA-256 `c7fa2b88ecf38e91da27e70112bdf7a35cb61015dec42d0734a978fe565e6d86`). The 25-code primary candidate has ERA5 weather for all 219,000 site-hours in 2021; 147,324 of these have observed and ratified PM2.5. January and February **2022** weather are also processed, but the 2022 integrated year is not built until all twelve months exist. The 14 processed weather months cover 1,607,808 source-code/hour keys. D1–D3 v1 and all prior pollutant/QA/DSM values remain unchanged.

Latest saved CDS monthly jobs: March 2022 `9527b90f-0929-4a12-b7f5-e8092c7ffc69`, April `4900acbe-d49b-4b95-b39b-c1c3e5f09896`, May `ebd6eeed-9d7e-4752-b4fd-eb210c6a7021` are QUEUED; none has returned a file. The three-job cap is full. The one-cycle script exits after recovery, processing, audit and at most one new month when capacity exists. It is safe to rerun after JupyterHub restart and does not rely on tmux:

```sh
PYTHONPATH=london/.deps python london/scripts/d4_cds_resume_once.py
PYTHONPATH=london/.deps python -m pytest -q london/tests/test_d4_cds_ledger.py london/tests/test_d4_cds_process.py london/tests/test_d4_cds_finalize.py london/tests/test_d4_weather_math.py
```

For recovery without new submissions use `PYTHONPATH=london/.deps python london/scripts/d4_cds_resume_once.py --no-submit`. Run the cycle only after a reasonable CDS queue interval; it uses saved provider IDs, downloads successful jobs without duplicating requests, and submits a distinct next month only when the queue slot and sample gates permit it. The full 2021–2024 D4-v2 is **PARTIAL**; do not call ERA5 operational or train/evaluate models. Full evidence and current manifest paths are in `results/d4_meteorology/D4_REPORT.md`.

---

# London D4 dashboard reconciliation and credential hold — 2026-11-25

User-supplied CDS dashboard entries reconcile to the D4 ledger: 9:37:42 PM Successful = immutable 20,736-byte 15 January 2022 sample; 9:43:53 PM Accepted = 15 July 2023 sample `bd8fa45d-1b55-4042-961e-415026f09950`; 10:00:20 PM Accepted = 2021 annual pilot `e7a4c048-b2ed-46a8-a94b-6a000aa50017`; 10:59:33 PM Accepted = January 2022 monthly pilot `2b739282-a2df-4270-a4da-5792196b6061`. Asia/Kolkata dashboard time is inferred from the three exact provider-created UTC seconds, not independently documented. See `results/d4_meteorology/dashboard_reconciliation_20261125.csv`. No job was cancelled or resubmitted. All three outstanding jobs remain Accepted/QUEUED according to the latest available evidence; no new GRIB, processed meteorology or integrated D4-v2 exists. The old D1–D3 v1 is unchanged.

The latest user instruction requires rotating the previously exposed CDS credential before further authenticated API use. The local private `~/.cdsapirc` still predates this requirement. `scripts/d4_cds_recover.py` and the monthly submitter enforce a rotation-time preflight. **Do not run authenticated CDS calls until the owner rotates and updates the file.** After that:

```sh
PYTHONPATH=london/.deps python london/scripts/d4_cds_recover.py auth-check
PYTHONPATH=london/.deps python london/scripts/d4_cds_recover.py sync
PYTHONPATH=london/.deps python london/scripts/d4_cds_recover.py download
```

`sync` checks the saved provider IDs; `download` retrieves only successful jobs into `london/data/raw/meteorology/reanalysis/`, validates native GRIB fields/hours/units/grid and records SHA-256. Do not submit a duplicate for any Accepted job. Once the July sample and first full-month source validate, continue the bounded 2021–2024 monthly/annual plan and integrate a new view under `london/data/processed/`. No training or forecasting evaluation is authorized. Full evidence: `results/d4_meteorology/D4_REPORT.md`.

---

# London D4 full-span acquisition queue — 2026-11-25

Latest direction is to acquire the full 2021–2024 ERA5 span with the saved London API template. Two earlier provider jobs were confirmed queued. One distinct January 2022 monthly pilot was submitted and accepted as provider ID `2b739282-a2df-4270-a4da-5792196b6061`; all three outstanding jobs are QUEUED in `results/d4_meteorology/cds_request_ledger.csv` and original manifests. The other IDs are July 2023 sample `bd8fa45d-1b55-4042-961e-415026f09950` and 2021 annual pilot `e7a4c048-b2ed-46a8-a94b-6a000aa50017`. No additional GRIB has returned; no D4 weather Parquet or v2 integrated view exists. The sole source remains the validated January 2022 one-day sample. Existing D1–D3 v1 hashes are unchanged. Sixteen relevant tests pass.

The acquisition is bounded to at most three queued/running jobs. The initial sample permits only the January 2022 monthly pilot; further monthly requests wait for July sample validation. Use the official provider IDs; never resubmit queued jobs. From the repository root:

```sh
PYTHONPATH=london/.deps python london/scripts/d4_cds_recover.py sync
PYTHONPATH=london/.deps python london/scripts/d4_cds_recover.py download
PYTHONPATH=london/.deps python london/scripts/d4_cds_validate.py
PYTHONPATH=london/.deps python london/scripts/d4_cds_submit.py era5_YYYYMM
```

Run the submit command only for a genuinely PLANNED distinct month after `sync`/`download` and the sample gate pass; it enforces the cap. Once complete source partitions exist, process them under `london/data/processed/meteorology/`, integrate a new D4-v2 under `london/data/processed/integrated/`, and retain the old view. Full evidence: `results/d4_meteorology/D4_REPORT.md`. No operational claim or model work is authorized.

---

# London D4 confirmed provider queue — 2026-11-25

Latest supervisor direction authorized using the existing private CDS configuration. Official authentication succeeded without printing the credential. Read-only CDS account recovery matched the exact saved requests: 15 July **2023** sample `bd8fa45d-1b55-4042-961e-415026f09950` and 2021 annual pilot `e7a4c048-b2ed-46a8-a94b-6a000aa50017`. Both were `accepted`/**QUEUED** on two polls; provider IDs, submission times and last checks are persisted in `results/d4_meteorology/cds_request_ledger.csv`. The July 2022 date in the latest prompt is inconsistent with the historical manifest. No new job was submitted, no extra GRIB returned, and D4-v2 does not exist. The sole validated raw CDS file remains the 15 January 2022 sample; D1–D3 v1 remains unchanged. D4 is paused at a confirmed external queue, not at authentication.

From repository root, recovery when the provider queue advances:

```sh
PYTHONPATH=london/.deps python london/scripts/d4_cds_recover.py sync
PYTHONPATH=london/.deps python london/scripts/d4_cds_recover.py download
PYTHONPATH=london/.deps python london/scripts/d4_cds_validate.py
```

`download` retrieves only `COMPLETED` jobs by saved provider ID and validates the native GRIB before saving it in `data/raw/meteorology/reanalysis/`. Do not run `d4_cds_submit.py` while either prior job is queued/running. After both samples validate, submit at most one new monthly partition at a time; process into `data/processed/meteorology/` and build a new integrated version only after complete year coverage. See the top of `results/d4_meteorology/D4_REPORT.md`. No model work is authorized.

---

# London D4 request recovery — 2026-11-25

Starting branch `research/controlled-validation-v5`, commit `b4013afe5b44e147afe063daa09d1e494c281590`, London clean. The previous CDS credential was reported exposed. Its private `~/.cdsapirc` file has mode 0600 but predates the prior D4 commit; rotation is **not verified**. The account owner has been asked to rotate it privately. **Do not run authenticated CDS commands until rotation and an authentication check succeed.** No credential value is printed, logged or stored in the repository.

Actual saved request plan: January 2022 sample SAVED; **July 2023** sample and 2021 annual pilot SUBMITTED with **UNKNOWN** server status because the old client saved no provider IDs. The prompt's July 2022 date conflicts with the manifest. No new CDS file or integrated v2 exists. `results/d4_meteorology/cds_request_ledger.csv` records all 51 requests and will persist provider IDs/statuses after read-only recovery. `scripts/d4_cds_recover.py` uses official `get_jobs`/`get_remote` and downloads only successful jobs; `scripts/d4_cds_submit.py` submits at most one new monthly job after existing jobs are resolved. Full D4 evidence is in `results/d4_meteorology/D4_REPORT.md`. The sample source hash and prior integrated v1 are unchanged. Fourteen relevant tests pass.

Recovery after the credential owner confirms rotation:

```sh
PYTHONPATH=london/.deps python london/scripts/d4_cds_recover.py auth-check
PYTHONPATH=london/.deps python london/scripts/d4_cds_recover.py sync
PYTHONPATH=london/.deps python london/scripts/d4_cds_recover.py download
PYTHONPATH=london/.deps python london/scripts/d4_cds_validate.py
```

Inspect the ledger before submitting any new request; retain UNKNOWN if an old provider job cannot be matched. Once both samples validate, submit one planned monthly ID at a time with `PYTHONPATH=london/.deps python london/scripts/d4_cds_submit.py era5_YYYYMM`, recover/download it, validate and process it under `data/processed/meteorology/`. Process any successful 2021 annual pilot using `d4_cds_process.py annual 2021` and integrate only after complete yearly coverage. Do not treat ERA5 as operational or start model work.

---

# London D4 authenticated continuation — 2026-11-25

Branch `research/controlled-validation-v5`, starting commit `3a4eeabf6a859b7b25842200f2d7441c79af1154`. The user's private CDS configuration was verified without exposing its token. One official ERA5 single-levels January 2022 sample is saved immutably at `london/data/raw/meteorology/reanalysis/cds_era5_single_levels/sample/sample_20220115.grib` (20,736 bytes; SHA-256 `5ced1297e8dd573d9b8be24051f36633582d34105dddf193f1bf6da0e780088a`). Native ecCodes validation confirms 24 UTC hours × six fields, K/Pa/m/m s⁻¹, 0.25° grid and all 158 site coordinates in bounds. The source-specific sample processor produces 3,792 station-hours in memory; read-only join to the 2022 v1 view retains PM2.5 and QA exactly. Eight new/relevant D4 tests pass. Existing pollutant, DEM and v1 integrated files remain unchanged.

The 15 July 2023 sample and 2021 annual ERA5 pilot were submitted, but their local client waits were interrupted after approximately 30 minutes without returned files. Their server-side state is unknown; check CDS **My Requests** before resubmitting an identical request. The official live dashboard showed 11,768 queued requests at 15:55 UTC. No complete annual ERA5, processed CDS weather or D4-v2 integrated dataset exists yet. No more requests were launched. The original 48-month plan remains intact; `results/d4_meteorology/cds_era5_annual_request_plan.csv` is a separate four-request alternative. A single validated sample permits only the 2021 pilot; both samples are required for 2022–2024. A complete transfer must stay under the 1 GiB cap. See `results/d4_meteorology/D4_REPORT.md` for evidence and source distinctions. ERA5 remains retrospective; operational and latency-simulated datasets remain blocked.

Exact recovery from repository root after source queue returns:

```sh
git branch --show-current
git rev-parse HEAD
git status --short -- london
PYTHONPATH=london/.deps python london/scripts/d4_cds_fetch.py sample_20230715
PYTHONPATH=london/.deps python london/scripts/d4_cds_fetch.py era5_2021_annual --manifest london/results/d4_meteorology/cds_era5_annual_request_plan.csv
PYTHONPATH=london/.deps python london/scripts/d4_cds_validate.py
PYTHONPATH=london/.deps python london/scripts/d4_cds_run_annual.py
PYTHONPATH=london/.deps python london/scripts/d4_cds_finalize.py
python -m pytest -q london/tests/test_d4_weather_math.py london/tests/test_d4_cds_process.py
```

Check CDS My Requests first; the fetch commands above apply only once prior server-side jobs have failed/expired or their results are ready. Do not run the full annual orchestrator until two-sample validation passes. The 2021 pilot may be processed independently after its immutable raw GRIB is saved. The CDS credential must stay private. No tmux or surviving JupyterHub process is assumed.

---

# London D4 CDS ERA5 access gate — 2026-11-21

**D4 status: BLOCKED BEFORE SAMPLE; no ERA5 acquisition or v2 integration.** Recovered branch `research/controlled-validation-v5` at `f0777ae1022cd2f8d442af7648872afadbfc074a`; London was clean, unrelated work untouched. D4 report: `london/results/d4_meteorology/D4_REPORT.md`. The D1–D3 retrospective v1 at `london/data/processed/integrated/retrospective_station_hour/year=YYYY/` and its dataset manifest remain unchanged. No D4 source or processed file exists. Full source check: 6,262 historical/preserved plus 5,148 new entries, all hashes OK. Existing v1 code commit and source-manifest hashes matched.

Official CDS ERA5 single-levels requires a personal token, dataset-term acceptance and `cdsapi`; none was established in the environment. The plan is in `london/results/d4_meteorology/cds_era5_request_plan.csv`: two one-day samples followed conditionally by 48 monthly requests, London-plus-buffer area [51.85,-0.75,51.15,0.50] N/W/S/E, six requested fields and 1 GiB transfer cap. The candidate request syntax still requires a live authenticated sample. The current 25-code weather mask audit is `existing_25_station_weather_coverage.csv`; no new station data or model result was produced.

Recovery commands from repository root:

```sh
git branch --show-current
git rev-parse HEAD
git status --short -- london
python london/scripts/d4_era5_plan.py
PYTHONPATH=london/.deps python london/scripts/d4_existing_coverage.py
PYTHONPATH=london/.deps python -m unittest discover -s london/tests -p 'test_d4_*.py' -v
```

An authorised user must configure private `~/.cdsapirc` and accept the ERA5 single-levels terms on CDS; never put the token in chat or Git. Then install `cdsapi>=0.7.7` in an isolated environment, acquire/validate only the two samples, measure transfer size and confirm variables/units/UTC/grid/precipitation intervals before any monthly request or processor is implemented. Rebuild into a new version only after all source partitions and hashes reconcile. Do not call retrospective data operational; no training or test work is authorised.

---

# London D1–D3 environmental engineering — 2026-11-21

**Current phase: D1–D3 completed as a bounded acquisition/integration audit; supervisor review pending.** Recovery branch `research/controlled-validation-v5`, starting commit `7181c2eda5e5626c753eb9485f37a567620ad966`. The London subtree began clean. Unrelated untracked Bengaluru work was preserved. Main report: `london/results/data_engineering/DATA_ENGINEERING_REPORT.md`. No model training, baseline fit, forecast score, test split or final protocol was produced.

Physical raw files are in `london/data/raw/`; processed files are in `london/data/processed/`. Prior paths are relative compatibility symlinks only, verified by SHA-256 and recorded in `migration_record.csv`. The accepted 2016–2025 pollutant and partial-2026 archives and DSM remain unchanged. New LAQN weather is `data/raw/meteorology/observations/laqn/{sample,screen,core,gapfill}/`; 2021 partial Open-Meteo ERA5-Land JSON is `data/raw/meteorology/reanalysis/open_meteo_era5_land/`. All per-file source paths/hashes are in `results/data_engineering/` manifests. The retrospective view is `data/processed/integrated/retrospective_station_hour/year=YYYY/london_retrospective_YYYY.parquet`; metadata is `data/processed/candidate_datasets/London-Retrospective/manifest.json`.

LAQN weather produced 539,857 numeric station-weather hours (all current-export P), including quarterly recovery of three failed annual requests. Open-Meteo stopped at HTTP 429 after seven 2021 batches: only 35 coordinates, 306,600 hours each of temperature/RH/dew; no numeric wind, pressure or precipitation. Standardized LAQN air quality has 35,240,507 numeric rows including 2026. The retrospective 2021–2024 station-hour view has 5,540,112 source-code/hour rows with all 12 pollutant source codes represented; weather is partial and the view is not model-ready. Strict operational and latency-simulated views are BLOCKED on historical publication/release evidence and approved latency policy, not silently substituted with reanalysis.

Recovery and verification from repository root:

```sh
git branch --show-current
git rev-parse HEAD
git status --short -- london
PYTHONPATH=london/.deps python london/scripts/d1d3_audit.py verify
PYTHONPATH=london/.deps python london/scripts/d1d3_audit.py integrity
PYTHONPATH=london/.deps python london/scripts/d1d3_audit.py coverage
PYTHONPATH=london/.deps python london/scripts/d1d3_audit.py joint
PYTHONPATH=london/.deps python -m unittest discover -s london/tests -p 'test_*.py'
```

Scripts are restartable and use existing raw files; external acquisition requires explicit `--fetch`. Recheck `unresolved_issues.md` before any new transfer. Do not rerun `d1d3_migrate.py` without confirming the physical paths and old links. No worker or tmux session must survive a restart. Next action: supervisor adjudicates additional weather acquisition/access, forecast-origin publication evidence, LAQN meteorological QA/direction convention, physical station identity, unit/QA policy and licensing before protocol freezing or training.

---

# London L1C operational feasibility — 2026-11-21

**Current gate: L1C evidence audit complete; strict operational primary BLOCKED; STOP for supervisor.** Starting branch `research/controlled-validation-v5`, commit `4f268352a3a66677c88c432023ea7615a063c521`, origin remote `https://github.com/svmtejas84/Capstone`; London was clean and unrelated untracked Bengaluru artifacts were preserved. L1C report: `london/results/l1c/L1C_REPORT.md`. Five accepted LAQN source partitions (16,899,171 bytes) passed read-only SHA-256 checks; the existing 6,253-file L1A audit remains the last full verification. Local disk ~91 GiB free, memory ~121 GiB available. Four focused L1C integrity tests pass.

LAQN hourly labels denote interval **starts**; its finalized 2016–2025 export lacks per-value first-publication/revision times. Its R values cannot be assumed available at forecast origins, though final R targets may be scored later under an approved rule. UKV CEDA and ECMWF MARS are operational forecast archive candidates, but no historical file/release sample has been verified; MIDAS Open release is retrospective and ERA5 is reanalysis. **STRICT OPERATIONAL METEOROLOGY NOT YET DEMONSTRATED.** No meteorology was downloaded. Candidate E chronology (2021–22 train, 2023 validation, 2024 test) is a mask-only preference, not a split. Geographic holdouts, density subsets, feature inputs, λ, comparison ledger and 24 h embargo remain unapproved. 2025 ratified concurrency is sharply lower than 2022–24. Raw archives and Bengaluru files were untouched; no training, fitting, evaluation, split materialization or notebook execution occurred.

Reproduce from repository root: `python london/scripts/l1c_pollutant_audit.py`; `PYTHONPATH=london/.deps python london/scripts/l1c_integrity.py`; `python -m unittest london.tests.test_l1c_integrity -v`; then inspect `london/results/l1c/` and the three amended candidate docs. The script prints **illustrative** coordinate-only density masks; its ordering is not a final station set. Do not run full weather acquisition or L2/L3 work. Ask LAQN/ERG for historical preliminary snapshots/version release logs and CEDA/ECMWF for sample access, historical product release evidence and licence terms; obtain supervisor authorization before a bounded weather sample or any different information-set protocol.

---

# London L1B protocol candidate — 2026-11-21

**Current gate: L1B documentation complete; STOP for supervisor review.** Recovered branch `research/controlled-validation-v5` at `865538fbd729382cf2ab7a0abbdabbe7ec8d8065`. London subtree was clean; unrelated untracked Bengaluru artifacts and notebook remain untouched. This session made no data download, model fit, split materialization, forecast evaluation, checkpoint or executable training notebook. Current L1B files are `london/docs/{STPIGNN_LONDON_FULL_PROTOCOL_CANDIDATE,NOTEBOOK_EXPERIMENT_ARCHITECTURE,LONDON_FULL_FEATURE_REGISTRY_CANDIDATE,EXPERIMENT_COMPARISON_MATRIX,UNRESOLVED_L1B_DECISIONS}.md` and `london/notebooks/README.md`.

The proposed primary network is the 25 Tier B ratified-only historical coverage passers, **subject to supervisor approval**; Tier A remains zero, historical instrument equivalence is not certified, and physical station identity remains partly unresolved. London-Full's suitable pollutant registry and missingness channels require input-width/fairness approval. Weather source/issue-time semantics, exact chronology, fixed geographic holdouts, density subsets, λ/control search, outcome statistics, resource envelope and LAQN publication/sharing rights remain open. The later Bengaluru-matched substudy is separate and not implemented. No L1B proposal is an approved split or model choice.

Recovery from repository root: `git branch --show-current`, `git rev-parse HEAD`, `git status --short -- london`, then read the five `london/docs/` files, `london/notebooks/README.md`, and `london/results/l1a/L1A_REPORT.md`. Before any L2/L3 work, obtain the supervisor's written adjudication of `london/docs/UNRESOLVED_L1B_DECISIONS.md` and a versioned protocol freeze. Do not start training or independent-test evaluation automatically.

---

# London L1A continuation — 2026-11-20

**Current gate: L1A data-only feasibility complete; STOP for supervisor review.** Recovered `research/controlled-validation-v5` at `1f7e974a3411e5dfe40306c76eef05a2f9597617`. Unrelated untracked Bengaluru outputs and `Untitled1.ipynb` were preserved. No acquisition or model job was active. Rechecked the acquisition hashes: 6,253/6,253 files OK, no problems. Resource check was ~91 GiB free and ~121 GiB available memory.

**L1A evidence:** 158 LAQN site codes; 78 PM2.5 codes, 76 exact-coordinate groups, actual physical-location count UNKNOWN. L0C tiers unchanged: A=0/B=27/C=8 on 35 old candidates. Expanded 2022–2025 historical nonnegative screen: 31 R-only and 36 R+P across archive codes; old L0C set stays 31 R / 35 R+P, with 25 Tier A+B R and 27 Tier A+B R+P. The one added combined-screen code KC1 is outside L0C and remains UNKNOWN. All hourly location concurrency, year coverage, pollutant intersections, temporal candidates, spatial options and density feasibility are in `results/l1a/`. All are descriptive; no final split or station set was selected.

Full report: `london/results/l1a/L1A_REPORT.md`. Reproduce with `PYTHONPATH=london/.deps python london/scripts/l1a_diagnostics.py` and run `PYTHONPATH=london/.deps python -m unittest discover -s london/tests -p 'test_l1a_*.py' -v`. The hourly concurrency CSV is regenerated locally and ignored due its size. Raw observations, Parquet, DSM and historical gate reports remain untouched. The DEM's five independent nearest-cell checks passed; all 254 station coordinates have saved samples. Four L1A tests pass.

LAQN licensing still needs written interpretation: local educational analysis/storage, manual CSV versus API terms, aggregate/model-parameter publication and raw third-party sharing. Tier B sufficiency, provisional observations, KC1, feature policy, weather, temporal design, geographic holdout and density design also need supervisor decisions. **Do not begin L1B, L2, or L3.**

---

---

# London L1-DATA acquisition continuation — 2026-11-19

**Current gate: L1-DATA acquisition complete; STOP for supervisor review.** Starting state was branch research/controlled-validation-v5 at commit a9da65e8cbc0accf2a721eebe794ef06cc6342f5 with a clean London subtree. All 394 Gate L0 source hashes were verified before new work. Final verification checked 6,253 raw/source/derived/report artifacts with no hash or manifest problems; 9 focused tests and archive self-test pass. `git diff --check` is clean. Unrelated untracked Bengaluru results were preserved. The final London-only commit is reported in the session response.

**Acquired archive:** official LAQN site forms for 158 site codes, exposing 20 distinct source species codes (13 pollutant/particulate and 7 meteorology) and 856 site/species pairs. The ten-year 2016-01-01 through 2026-01-01-exclusive hourly archive has 541 accepted, SHA-256 verified partitions, 2,218,438,270 raw bytes, and 33,310,678 numeric values from 157 site codes across 12 species codes. QA: 30,249,648 R, 3,061,030 P, zero unknown; 140,618 negatives retained. All 35 prior two-year PM2.5 candidates reappear in the 2022–2025 PM25m data. Ten-year Parquet has 4,535 files / 33,310,678 rows. The separate Jan-Oct 2026 extract has 106 requests, 83 sites, 1,929,829 numeric values and 356 Parquet files. The completed Copernicus GLO-30 DSM clip samples all 254 site coordinates in existing LAQN metadata.

**Integrity and limitations:** eight ten-year server responses that exceeded LAQN's ASP response buffer are preserved and hashed but excluded; bounded partitions replaced them. One partial-2026 connection reset was retried successfully. LAQN raw redistribution terms remain ambiguous; raw data are local and ignored by Git. The returned LAQN units reflect a provider mass-unit export choice, not proven instrument-native units. The source-code inventory includes seven meteorological codes, but no meteorology records were downloaded. DUSTm has only 2016–2019 numeric rows; BENZm returns no numeric values. Black carbon was not exposed in inspected LAQN site forms. Co-located station codes were not merged. See results/historical_acquisition/ACQUISITION_REPORT.md and its linked tables.

No training, baseline fitting, forecast scoring, test-period selection, model tensor construction, or Bengaluru modification occurred. The acquisition authorization is complete; it does not authorize L1 protocol freezing or modeling.

Recovery commands from repository root (all fetch commands are idempotent; raw files are immutable):

    git branch --show-current
    git rev-parse HEAD
    git status --short
    python london/scripts/historical_inventory.py report
    python london/scripts/historical_archive.py self-test
    python london/scripts/historical_archive.py plan
    python london/scripts/historical_archive.py fetch --workers 4
    python london/scripts/historical_archive.py audit
    python london/scripts/historical_2026.py plan
    python london/scripts/historical_2026.py fetch --workers 3
    python london/scripts/historical_2026.py report
    python london/scripts/historical_coverage.py summarize
    python london/scripts/historical_coverage.py reconcile
    python london/scripts/historical_coverage.py joint
    python london/scripts/historical_identity.py
    PYTHONPATH=london/.deps python -m unittest discover -s london/tests -p 'test_historical_*.py' -v
    PYTHONPATH=london/.deps python london/scripts/historical_dem.py self-test
    PYTHONPATH=london/.deps python london/scripts/historical_dem.py build
    python london/scripts/historical_parquet.py all
    python london/scripts/historical_summary.py
    python london/scripts/historical_report.py
    python london/scripts/historical_verify.py

Raw LAQN CSVs and the rejected buffer-error responses are in ignored london/data/raw/historical_laqn/. Persistent fetch logs are in ignored london/logs/runs/historical_archive.jsonl and historical_2026.jsonl. DEM source files are in ignored london/data/raw/dem/; the raster clip is ignored under london/data/interim/dem/. Analytical Parquet is ignored under london/data/processed/. SHA-256 digests, source URLs, bytes and retrieval times are in the small acquisition manifests.

Environment: Python 3.9.7; requests 2.32.5; Beautiful Soup 4.10.0; pandas 2.3.3; PyArrow 21.0.0; base NumPy 1.26.4. An isolated ignored london/.deps environment supplies rasterio 1.4.3, NumPy 2.0.2, Shapely 2.0.7 and pyproj 3.6.1. Pins are in london/requirements_historical.txt.

**Next action:** supervisor reviews data coverage, provider unit interpretation, station co-location, raw redistribution terms, and whether/when to authorize L1 experimental protocol design. Do not automatically proceed.

---

# London L0C continuation, 2026-11-18

**Current gate: L0C complete; supervisor decision pending.** Recovered branch `research/controlled-validation-v5` at `39d48be8ffb5e845e651e2f7b6958c9c25ecaf30`; London was clean, and unrelated untracked Bengaluru files were preserved. The authoritative current report is `london/results/gate_l0c/GATE_L0C_REPORT.md`. All 394 L0, 140 L0B quality and 15 L0B official-source hashes verified; three additional official PDFs are archived under ignored `london/data/raw/l0c_sources/` and hashed in `additional_sources_manifest.csv`. No required source is missing. No worker or tmux session is needed or assumed to survive a restart.

**Proposed measurement tiers (not inclusion approval): A 0, B 27, C 8.** Among the 35 original two-year nonnegative coverage candidates, 31 have at least 17,520 ratified nonnegative hours; 25 of those are Tier A+B. All 35 pass with R+P, of which 27 are Tier A+B. The original 916,633 candidate hours split into 835,395 R and 81,238 P, with no unknown quality flags. The 5,527 negative readings (5,511 R) were kept out of the historical screen, with signed-value sensitivity separately reported; no station count changes. The 25 Tier A+B R-qualified stations average 18.85 and median 20 simultaneously observed stations; 70.82% of their station-origin pairs have a complete 12-hour R-only history. The reported 6,039 hours with >=30 among all 35 R+P correspond to **17.22%**, correcting the 16.4% in the assignment.

**No Tier A certification was fabricated.** Tier B is network-supported with incomplete model/replacement/correction timelines. Tier C is insufficient documentation, not proof of unsuitable data. LAQN/Defra QA documentation supports interpretation of R/P flags but cannot certify all station instruments. LAQN raw redistribution terms remain unclear; raw JSON/CSV were neither modified nor committed. No L1 protocol, training, test partition, forecast score, architecture or Bengaluru result was touched.

**Next action:** Supervisor adjudicates whether to accept a qualified Tier A+B R-only primary standard, whether provisional observations are sensitivity only, whether the effective 25-station R-qualified network supports density and held-out-station questions, whether the unchanged two-year screen is retained, and whether L1 may begin. If full historical reference equivalence is required, request the dated provider instrument/correction register listed in `unresolved_evidence.md`. Obtain written LAQN licensing clarification before any raw public release. Do not begin L1 automatically.

Recovery from repository root (diagnostics use archived sources only):

```sh
git branch --show-current
git rev-parse HEAD
git status --short
python london/scripts/l0c_fetch_sources.py     # cache check; network only for missing PDFs
python london/scripts/l0c_diagnostics.py self-test
python london/scripts/l0c_diagnostics.py report
```

Environment: Python 3.9.7, NumPy 1.26.4, requests 2.32.5, Beautiful Soup 4.10.0. Persistent ignored source-fetch log: `london/logs/runs/l0c_sources.log`. Source URLs, sizes, times and SHA-256 are in the manifests. The reviewed L0C audit deliverables were committed as `4d1bf4aac30ff0d68989eeeb927d41dbcedb042d`. See `ACTIONS.md` and `DECISIONS.md` for decisions and execution history.

---

# London L0B continuation, 2026-11-17

**Current gate: L0 OPEN, supervisor adjudication pending.** This L0B audit began on branch `research/controlled-validation-v5` at commit `cd42f7fcd295e6dcfea69120cea1ce86ef9ea2a7`; the reviewed L0B deliverables were committed as `b5a30b6487ecf19b77bbad913f315729fb4deeeb`. The report at `london/results/gate_l0b/GATE_L0B_REPORT.md` is the current evidence summary. The historical two-year observed-hour coverage count remains 35/85 LAQN PM25 codes and 916,633 candidate nonnegative station-hours. **Fully verified eligible: 0; potentially eligible pending evidence: 35; actual eligible count: UNKNOWN.** The 30-station target is not a hard stop. No London training, test scoring, partition choice or L1 work is authorised.

The official LAQN manual hourly CSV adds an R/P flag absent from the API: all 140 candidate site-year CSVs are saved immutably and hashed in `results/gate_l0b/quality_csv_manifest.csv`; all 916,633 L0-counted API hours match a CSV hour and value within 0.11 µg/m³. Flags: 835,395 R, 81,238 P; 23 stations all R, 12 mixed. The 2022 LAQN annual report gives an instrument-family label for 29 candidates, but no exact model/configuration/operating dates across 2022–2025. Four AURN-labelled stations were crosswalked with Defra and not double-counted. The complete 12-hour source-window total is 859,336; concurrent observed stations range 16–33. LAQN API OGL-v2 language, API terms v1.1 clause 9 and website use restrictions conflict for redistribution. Raw JSON and CSV remain under ignored `london/data/raw/`; persistent download logs are under ignored `london/logs/runs/`. No required download remains failed; the initial ratification-page HTTP 500 was resolved with a full-query URL.

**Next action:** Supervisor/provider request for a dated 2022–2025 station PM2.5 model and replacement register, reference/equivalence certifications, Fidas Method 11/hourly correction status, provisional-hour and negative-reading treatment, plus written licensing clarification. Reassess station eligibility under the unchanged coverage rule, then return to supervisor; do not begin L1 automatically. If records cannot be obtained, ask the supervisor whether a narrower replication is scientifically defensible. No background process is required or assumed to survive restart.

Recovery from repository root (fetches are idempotent and never replace saved raw files):

```sh
git branch --show-current
git rev-parse HEAD
git status --short
python london/scripts/l0b_fetch_sources.py
python london/scripts/l0b_fetch_quality.py
python london/scripts/l0b_quality_audit.py
python london/scripts/l0b_station_audit.py
python london/scripts/l0b_availability.py self-test
python london/scripts/l0b_availability.py report
```

Environment: Python 3.9.7, NumPy 1.26.4, requests 2.32.5, Beautiful Soup 4.10.0. Source lists, URLs, retrieval dates and SHA-256 digests are in `official_sources_manifest.csv` and `quality_csv_manifest.csv`. See `ACTIONS.md` and `DECISIONS.md` for the audit trail.

---

# London L0 recovery and continuation

Repository `/home/jupyter-1nt23cb058/Capstone`, branch `research/controlled-validation-v5`, starting commit `ca40cea6a247a4549dbccdbac292e03ce00e30d1`. Before this session no `london/` workspace, report, script, dataset, London commit, or active London worker existed. The preliminary M0/v2i audits had an UNKNOWN eligible count; v2i's 35 sites were rounded annual-capture candidates. Unrelated untracked Bengaluru artifacts were preserved.

**Current gate: L0 BLOCKED on eligibility certification.** The supervisor removed 30 stations as a hard stopping threshold on 2026-11-16 while retaining the two-year observed-hour and instrument-quality criteria. The final LAQN raw inventory covers 85 PM25 codes and 210/210 active site-years in 2022–2025. Exactly 35 have at least 17,520 distinct finite nonnegative observed hours; they are coverage candidates only. Historical instrument settings, Fidas correction where relevant, per-hour quality/ratification status, and the precise API redistribution licence remain unresolved. **Actual eligible station count UNKNOWN.** The 30-station decision rule has not been reached. No London neural or baseline training, test scoring, partition finalization, or protocol freeze occurred.

Artifacts: `london/results/gate_l0/GATE_L0_REPORT.md`, `station_year_inventory.csv`, `station_eligibility.csv`, `site_details_inventory.csv`, `source_manifest.csv`, and `inventory_summary.json`. The manifest hashes all 394 immutable local source files under ignored `london/data/raw/laqn/`; 98 observation responses fetched in the initial broad pass are extra but retained. `london/logs/runs/l0_fetch.jsonl` is the ignored local request log. Python 3.9.7, requests 2.32.5, Beautiful Soup 4.10.0. A first broad fetch was interrupted to reduce work; the optimized pass completed all required files. No required download failure remains. No worker is expected to survive a JupyterHub restart.

Remaining authorized L0 action, if source evidence can be obtained: request or locate provider-backed 2022–2025 station instrument models/effective dates, Fidas Method 11/correction and per-hour or period quality status; crosswalk AURN-labelled LAQN sites and clarify LAQN API data terms. Recompute eligibility with the same two-year rule and return the result for supervisor review. If provider evidence is unavailable, ask the supervisor to decide whether the resulting uncertainty supports a narrower study; do not classify UNKNOWN as pass or fail.

Recovery from repository root:

```sh
git branch --show-current
git rev-parse HEAD
git status --short
python london/scripts/l0_laqn_inventory.py fetch --workers 4
python london/scripts/l0_laqn_inventory.py fetch-details --workers 4
python london/scripts/l0_laqn_inventory.py report
```

The acquisition commands are idempotent; existing raw response files are never replaced. Network access is needed only for missing files. The final report is the authoritative evidence summary. Do not proceed to L1 or training without explicit supervisor approval.
