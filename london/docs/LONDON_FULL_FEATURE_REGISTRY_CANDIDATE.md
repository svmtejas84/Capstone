# London-Full feature registry candidate

**L1C availability amendment (2026-11-21):** The archived final R/P values have no per-value first-publication or revision history. All 12 numeric pollutant codes remain archived, but none is currently certified as a strict operational **input** at historical forecast origins. PM25m R may remain a later-scored target. The [L1C pollutant audit](../results/l1c/pollutant_availability_audit.csv), [information contract](../results/l1c/operational_information_contract.md), and [feature resolution](../results/l1c/feature_registry_resolution.md) govern any future input eligibility. Final R must not be treated as real-time provisional data.

**Status:** evidence-based candidate only. Sources: [L1A pollutant inventory](../results/l1a/pollutant_inventory.csv), [joint masks](../results/l1a/joint_feature_availability.csv), [acquisition report](../results/historical_acquisition/ACQUISITION_REPORT.md), [meteorology requirements](../results/l1a/meteorology_requirements.md), and the [corrected Bengaluru register](../../final_blr_results/controlled_validation_v5/COMPLETE_IMPLEMENTATION_REGISTER.md). All time-varying inputs need source timestamps no later than forecast origin under a documented release-latency policy.

| Source code | Scientific role and source unit caveat | Candidate treatment | Evidence/decision needed |
|---|---|---|---|
| `PM25m` | PM2.5 target and lagged input; LAQN returned mass unit | Core, R-only target proposal | Preserve signed raw values; approve negative-value and strict-prior input rules. |
| `PM10m` | PM10; returned `ug/m3` or correction-labelled `ug m-3` variants | Core candidate with mask | Verify per-series correction/unit comparability before harmonization. |
| `NO2m` | NO2 mass concentration | Core candidate with mask | Confirm source unit and QA by station/period. |
| `NOm` | NO mass concentration | Candidate with mask | Retain distinct species/unit; verify QA and scientific rationale. |
| `NOXm` | NOx reported as NO2 equivalent in some exports | Candidate with mask | Do not derive from or merge with NO/NO2 without rule and unit check. |
| `O3m` | Ozone mass concentration | Candidate with mask | Verify QA and local availability. |
| `SO2m` | SO2 | Conditional sparse channel | Only 0.54% same-site/hour overlap with R PM25 on 25 sites; approve whether a largely absent channel is informative. |
| `COm` | CO, returned `mg m-3` | Conditional; no direct primary-site overlap | Zero same-site/hour overlap on 25/27 candidates. Cross-site fusion would change information flow and needs design approval. |
| `FINE` | Separate fine-particle series | Do not equate with `PM25m`; conditional | Historical method, size definition, and comparability unresolved. |
| `PM1m` | PM1 particulate | Archive only pending QA | No ratified numeric observations in ten-year archive. |
| `TSPm` | Total suspended particulate | Archive only pending QA | No ratified numeric observations in ten-year archive. |
| `DUSTm` | Dust particulate | Exclude from proposed primary | Non-reference-equivalent label, 2016–2019 only, no ratified numeric observations. |

`BENZm` was exposed in metadata but had no numeric archive values; it is **not** one of the 12 numeric species. The archived seven LAQN meteorological codes have no acquired observation series and are not silently model inputs. Source labels are not merged merely because they look chemically similar.

On the 25-site Tier A+B R-only candidate network, same-site/hour R overlap conditional on PM25 observation is 76.3% for PM10, 80.6% for NO2, 69.4% for PM10+NO2, 0.54% for SO2, and 0% for CO. Across all 78 PM25 source codes, the exact five Bengaluru pollutant channels coexist for 7,466 R station-hours, 0.35% of R PM25 station-hours; on the 25/27 candidate sets the full combination is absent. These are observation-mask diagnostics, not feature-importance claims.

## Non-pollutant roles

| Role | Candidate representation | Constraint |
|---|---|---|
| Wind | 10 m u/v or source speed/direction; derived FROM compass direction and transport-TO bearing | Source convention and issue-time availability must be established. Do not reuse Bengaluru station-0 shared weather without approval. |
| Weather | Gust, 2 m temperature, relative humidity/dewpoint, surface pressure; precipitation conditional | ERA5/ERA5-Land are delayed reanalyses. Decide retrospective versus operational information set before acquisition. |
| Elevation | Copernicus GLO-30 2021 DSM sampled at station coordinates | Surface height, not bare earth; verify station coordinate/relocation and temporal static assumption. |
| Time | Cyclic hour-of-day and day-of-year | Deterministic from UTC forecast origin; explicit local-time semantics if needed. |
| Missingness | Per-channel observed flag and source age; possibly QA category | Preserve R/P provenance; model fill must be train-fitted and cannot create an observed target. |

## Proposed sparse-input representation

For each eligible station/hour/channel, retain source code, original value and unit, QA, and actual observation time in the stored analytical record. Construct a value channel only after approved unit mapping and train-only transformation; pair it with an observed mask and bounded age. A neutral numeric fill for a missing *input channel* is allowed only with the mask and cannot be interpreted as measured concentration. Do not require a station to observe all channels and do not remove an eligible PM25 target site for missing secondary pollutants. Decide whether to forward carry only values known before the issue time, maximum age, and how to represent never-observed channels before L2. Negative PM25 values must remain recoverable.

This full registry changes the 18-channel corrected Bengaluru input contract and therefore the first GINE/GRU input layers and parameter count. Any adapter or cross-site feature fusion is also a material architecture/interface choice. Freeze those changes and comparison fairness through supervisor approval; do not silently edit the GINEConv–GRU backbone. The later Bengaluru-matched substudy needs its own preregistration and is not implemented here.
