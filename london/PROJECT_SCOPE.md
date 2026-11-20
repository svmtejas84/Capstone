# Project scope

Current gate: L1A data-only feasibility audit complete; awaiting supervisor review. The 2026-11-16 amendment removed 30 qualifying stations as a hard stopping threshold while retaining the historical two-year observation criterion. L0/L0B/L0C and L1-DATA/L1A evidence does not authorize L1B, L2, or any training/evaluation.

The Bengaluru research and existing historical outputs are frozen. London data, scripts, reports, logs, and future experiments belong under this directory. No chronological test partition is finalized by L0.

## 2026-11-19 acquisition amendment

The supervisor authorized Phase L1-DATA acquisition only. The bounded official LAQN hourly pollutant archive for 2016–2025, a separate complete-month January–October 2026 extract, and a Copernicus GLO-30 DSM clip have been acquired and reported in `results/historical_acquisition/ACQUISITION_REPORT.md`. This authorization is complete. It does not authorize protocol freezing, pollutant-channel selection, station inclusion changes, model training, baseline fitting, or forecasting evaluation. Any L1 research design must return for supervisor adjudication.

### L1A status — 2026-11-20

The expanded archive has been audited for station identity, PM2.5 coverage, effective concurrency, pollutant co-availability, temporal/geographic feasibility, DEM integrity, meteorology requirements and licensing. The actual physical-location count is UNKNOWN; 78 PM2.5 source codes occupy 76 exact-coordinate groups. Existing evidence tiers remain A=0, B=27, C=8 for the original L0C candidates; 25 Tier A+B codes meet the historical coverage screen R-only and 27 meet it R+P. One additional combined-screen code (KC1) is outside L0C and remains UNKNOWN. Candidate temporal schedules, holdout strategies and density designs are proposals only. **Stop for supervisor adjudication; do not freeze L1 protocol or start L2/L3.** See `results/l1a/L1A_REPORT.md`.
