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
