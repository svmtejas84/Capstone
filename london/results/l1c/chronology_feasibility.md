# Chronological feasibility — availability only, no split materialized

Source: [L1A annual density](../l1a/annual_network_density.csv) and [PM25 annual coverage](../l1a/pm25_annual_coverage.csv), filtered to the 25 L0C Tier A+B R-only 2022–2025 coverage passers. Counts are final-archive **target-observation masks**, not historically available input values or scoreable operational origins. Annual site counts/means are: 2020 15 / 11.35; 2021 21 / 16.82; 2022 25 / 20.34; 2023 25 / 22.18; 2024 25 / 20.91; 2025 20 / 12.47. The 2025 R drop is material. No pollutant concentrations or model outputs were used.

All intervals below are half-open UTC **target-time** proposals. A one-day embargo separates adjacent phases to cover the 24 h maximum horizon provisionally; exact forecast-origin and 12-hour carry-in rules still require approval. Counts below are nominal, before embargo or issue-time filtering.

| Candidate | Train | Validation | Independent test | Nominal R target rows (train / val / test) | Availability assessment |
|---|---|---|---:|---:|---|
| **E (conditional preference)** | `[2021-01-01T00:00Z,2023-01-01T00:00Z)` | `[2023-01-02T00:00Z,2024-01-01T00:00Z)` | `[2024-01-02T00:00Z,2025-01-01T00:00Z)` | 325,470 / 194,275 / 183,707 | Denser train years than 2016–20; 2023–24 have 25 R sites. Short two-year training history and 2021 site growth remain concerns. |
| **D (later/longer train)** | `[2020-01-01T00:00Z,2024-01-01T00:00Z)` | `[2024-01-02T00:00Z,2025-01-01T00:00Z)` | `[2025-01-02T00:00Z,2026-01-01T00:00Z)` | 619,416 / 183,707 / 109,213 | More training years but 2020 has only 15 R sites and 2025 test has only 20 sites, mean concurrency 12.47. UKV archive's current May-2025 update raises separate weather coverage doubt. |
| **C (L1B reference)** | `[2016-01-01T00:00Z,2021-01-01T00:00Z)` | `[2021-01-02T00:00Z,2023-01-01T00:00Z)` | `[2023-01-02T00:00Z,2026-01-01T00:00Z)` | 348,283 / 325,470 / 487,195 | Early train network is sparse; test mixes high R 2023–24 with low R 2025. UKV begins only March/April 2016. |

E is the strongest **data-mask-only** candidate for a denser fixed-network experiment, but no schedule is operationally feasible yet: no historical LAQN predictor-version ledger and no validated weather sample/release ledger. Choosing E does not imply 2024 concentrations or forecast scores are favorable. The supervisor may instead prioritize longer training or a 2025 test after release and network gaps are resolved. Partial 2026 is excluded. No final split IDs, target masks, or independent-test records were created.
