# Geographic holdout and station-density feasibility — mask-only

The 25 Tier A+B R-only source codes remain a **candidate**, not an approved physical-site set. L1A reports 15 Roadside, 7 Urban Background, 1 each Kerbside/Suburban/Industrial, with nearest-neighbor median 1.86 km and maximum 5.85 km. BQ9/BX9 and KC1/KF1 exact-coordinate pairs in the larger archive require historical identity resolution. Any held-out location must withhold all aliases/replacements; no source code may bridge training and geographic evaluation. Do not choose evaluation sites from concentration values.

**Candidate design:** reserve five geographically dispersed, site-type-aware locations, leaving at most 20 training locations for 5/10/15/20 nominal density levels. Five is a feasibility placeholder, not a finalized set. Select locations from coordinates, identity evidence, operation dates and observation masks, then publish their IDs, type mix and distances before any training. Hold target stations, timestamps, weather information set and target mask fixed across density cells. Compare at the same historical period. A strict unseen-site run must exclude all held-out PM25 history from fitting; any inference-time history policy needs an explicit rule.

`london/scripts/l1c_integrity.py` generated an **illustrative coordinate-only farthest-first ordering** of the 25 sites and counted R PM25 hourly masks; it did not choose a holdout. The ordering is not a balanced final sampling plan (the 5-site prefix is 3 Roadside, 1 Urban Background, 1 Industrial). The values below show that nominal density and effective concurrent density diverge. “≥80%” means simultaneous R observations at at least 4/8/12/16 of the 5/10/15/20 listed sites, respectively.

| Year | Nominal sites | Mean concurrent R sites | Median | Hours ≥80% of nominal |
|---:|---:|---:|---:|---:|
| 2022 | 5 / 10 / 15 / 20 | 4.56 / 8.87 / 12.47 / 16.99 | 5 / 9 / 12 / 17 | 96.94% / 94.61% / 76.99% / 80.00% |
| 2023 | 5 / 10 / 15 / 20 | 4.89 / 8.96 / 13.39 / 18.02 | 5 / 9 / 14 / 18 | 99.75% / 98.06% / 96.91% / 97.84% |
| 2024 | 5 / 10 / 15 / 20 | 3.21 / 8.09 / 11.65 / 16.37 | 3 / 8 / 12 / 16 | 34.80% / 66.79% / 54.53% / 69.73% |
| 2025 | 5 / 10 / 15 / 20 | 2.18 / 5.41 / 7.23 / 9.09 | 2 / 5 / 7 / 8 | 0% / 8.77% / 0% / 0% |

The 5-site prefix drops sharply in 2024, showing that a coordinate-only ordering is **not sufficient** for a fixed test period; availability and site type must enter a preregistered balanced selection. The 20-site prefix has only 9.09 mean observed sites in 2025, so a 20-site label must not be presented as 20 contemporaneous sensors. Five holdouts are feasible by nominal count but their scoreable R target hours and geographic independence must be audited after identity resolution. No final holdout, subset or test partition was saved.
