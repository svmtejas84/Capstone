# London independent replication

This workspace contains the London environmental-data inventory and historical archive. Gate L0/L0B/L0C eligibility reports remain unchanged. The L1-DATA acquisition report documents the 2016–2025 LAQN multi-pollutant archive, separate 2026 partial-year extract, station coverage, source QA, and Copernicus elevation mosaic.

Raw LAQN observations and DEM source rasters are local, immutable acquisition evidence under ignored `data/raw/`. Observed-only analytical Parquet files and the clipped DEM are under ignored `data/processed/` and `data/interim/`. Their small manifests, source inventories, scripts, tests, and reports are versioned here.

Current research authorization after acquisition: **stop for supervisor review**. Dataset acquisition does not authorize L1 experimental-protocol freezing, model training, baseline fitting, test partition selection, or forecasting evaluation. Read `logs/RESUME.md` first to recover the latest state and exact commands.
