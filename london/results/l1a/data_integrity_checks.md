# L1A data integrity and reproducibility checks

## Recovered repository and source state

- Branch: `research/controlled-validation-v5`.
- Acquisition commit verified at recovery: `1f7e974a3411e5dfe40306c76eef05a2f9597617`.
- At recovery, the working tree had unrelated untracked Bengaluru archives/results and `Untitled1.ipynb`; they were preserved. No London-specific changes were present.
- No acquisition process was running. The prior 2016–2025 and partial-2026 acquisition manifests are complete. No downloads were repeated.
- Initial resource check: approximately 91 GiB free disk and 121 GiB available memory.

## Manifests and row counts

The committed acquisition checksum report covers 6,253 source/derived files with 6,253 `OK` and no problems. The same verifier was rerun read-only for L1A on 2026-11-20: again 6,253 `OK`, zero problems. The accepted 2016–2025 archive has 541 partitions and 2,218,438,270 raw bytes; the separate partial-2026 manifest has 106 saved requests. Ten-year observed-only Parquet has 4,535 parts and 33,310,678 rows, exactly reconciled to numeric source CSV values at L1-DATA. The archive has 30,249,648 R, 3,061,030 P, zero numeric unknown-QA values, and retains 140,618 negative numeric values. No raw observation or Parquet was edited for L1A.

L1A filters read the Parquet partitions by source species, UTC year and (for feature overlap) bounded source-site codes. Values are not read for the coverage, concurrence, or joint-mask calculations beyond the observed row/QA mask. The 2026 partial year is excluded. No missingness is filled. Eligibility screen calculations subtract negative counts to preserve L0C's finite-nonnegative 17,520-hour rule; ordinary availability masks retain negative numeric observations as observed, matching the acquired archive's observed-value convention. Both policies are identifiable in source tables.

## Output validation

- Reconcile PM2.5 annual counts to `historical_acquisition/data_quality_summary.csv` for source code PM25m.
- Compare tier totals against `gate_l0c/measurement_evidence_register.csv` and coverage flags against `gate_l0c/station_eligibility_l0c.csv`.
- Treat exact coordinates and <=100 m pairs as flags only; do not merge station records or certify instrument identity.
- Validate network concurrency by counting unique UTC station-hours per coordinate group; R-only masks keep only QA `R`; R+P masks keep `R` and `P`.
- Validate feature intersections by exact `(source_site_code, UTC timestamp)` key intersection; preserve species codes and QA policy.
- Validate DEM station samples with five direct raster cell reads against the saved elevation table, within its 0.0001 m rounding.

Reproduction from repository root:

```sh
PYTHONPATH=london/.deps python london/scripts/l1a_diagnostics.py
PYTHONPATH=london/.deps python -m unittest discover -s london/tests -p 'test_l1a_*.py' -v
```

`l1a_output_manifest.csv` records byte size and SHA-256 for each generated L1A file (excluding its own self-referential digest). It includes the local hourly availability mask.

The workflow is read-only against all raw and processed source data. It writes only L1A summaries and masks. No forecasts, scores, train/validation/test arrays, or model inputs are produced.
