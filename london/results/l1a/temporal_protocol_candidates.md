# Candidate chronological schedules — proposals only

All counts below use the 25 L0C Tier A+B ratified-screen source codes and the expanded archive's R mask. They are descriptive observation counts, not forecast-origin eligibility, scored targets, or finalized partitions. The count does not apply a one-day embargo at the boundary; the proposed schedule reserves 24 h around each cut for the maximum 24 h horizon. Calendar boundaries are UTC. Input histories may use earlier observations only if a later protocol explicitly approves that causal carry-in.

| Candidate | Training targets | Validation targets | Test targets | Nominal R target observations (train / val / test) | Sites with any R rows (train / val / test) | Assessment |
|---|---|---|---:|---:|---|---|
| A | `[2016-01-01T00:00Z, 2021-01-01T00:00Z)` | `[2021-01-02T00:00Z, 2022-01-01T00:00Z)` | `[2022-01-02T00:00Z, 2026-01-01T00:00Z)` | 348,283 / 147,324 / 665,341 | 15 / 21 / 25 | Long test interval and later coverage; old training period has limited fixed-network support. |
| B | `[2016-01-01T00:00Z, 2019-01-01T00:00Z)` | `[2019-01-02T00:00Z, 2020-01-01T00:00Z)` | `[2020-01-02T00:00Z, 2022-01-01T00:00Z)` | 178,981 / 69,631 / 246,995 | 9 / 10 / 21 | Shorter test, but sparse fixed-network training history and rapid network growth across phases. |
| C | `[2016-01-01T00:00Z, 2021-01-01T00:00Z)` | `[2021-01-02T00:00Z, 2023-01-01T00:00Z)` | `[2023-01-02T00:00Z, 2026-01-01T00:00Z)` | 348,283 / 325,470 / 487,195 | 15 / 25 / 25 | More validation history and three-year test; preserves the network growth discontinuity. |

Counts come from `pm25_annual_coverage.csv` by summing hourly R observations on the fixed L0C 25 source codes. The schedule's embargoed edge hours are not subtracted from these round-number diagnostics, so actual counts would be slightly lower. No targets were scored and no partition arrays were written.

**Recommendation:** compare A and C at protocol review. B is a useful older-period sensitivity only if its sparse training coverage is acceptable. The acquisition starts in 2016, but the fixed 25-station network has R observations at 15 codes during 2016–2020, at 21 in 2021, and at all 25 in 2022–2025. The 2025 R total falls relative to P-inclusive observations; ratified counts must be reviewed by station before choosing a protocol. Use season-complete calendar windows; do not choose periods based on concentration values or future scores.

All schedules remain unapproved. No test partition or forecast-origin set was created.
