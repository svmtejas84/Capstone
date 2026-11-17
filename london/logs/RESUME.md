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
