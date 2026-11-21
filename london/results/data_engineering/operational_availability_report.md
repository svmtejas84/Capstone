# Forecast-origin information audit

The L1C [information contract](../l1c/operational_information_contract.md) requires the exact dynamic input version to have completed its measurement interval and been available by origin `t`. A valid-time join alone does not meet that contract.

| Dataset class | D1–D3 status | Reason |
| --- | --- | --- |
| London-Retrospective | **BUILT, PARTIAL WEATHER, NOT MODEL-READY** | The 2021–2024 station-hour view joins final LAQN pollutant/weather observations and partial 2021 Open-Meteo ERA5-Land values by their UTC valid times. Publication times are null. |
| London-Operational | **BLOCKED; not created** | Final LAQN pollutant and weather exports lack historical first-publication/version records; no archive of issued and historically released weather forecasts was acquired. |
| London-Latency-Simulated | **BLOCKED; not created** | No provider-backed, period/product-specific publication-latency policy has been established or approved. |

LAQN [hourly download help](https://www.londonair.org.uk/london/asp/datasite.asp?info=help) labels an hour by interval start. LAQN [ratification guidance](https://www.londonair.org.uk/london/asp/datasite.asp?info=rati) describes later review and finalization. Neither a final R nor a current P flag establishes the source version seen at an historical origin. The standardized pollutant and LAQN weather tables therefore carry null `first_publication_utc` and an explicit retrospective information class. They may support an approved retrospective study or later-scored targets, but cannot enter a strict operational predictor view without new evidence.

Open-Meteo's ERA5-Land extract is a retrospective point representation. Its hourly `utc_timestamp` is the reanalysis valid time, not a forecast cycle, issue time or delivery time. The five unsupported requested fields remain null. No reanalysis value was copied into an operational view. Station identity remains by source code, with provisional coordinate grouping only; physical-location alias resolution and final station policy remain open.

The 2021–2024 retrospective view is under `london/data/processed/integrated/retrospective_station_hour/year=YYYY/`, with version metadata under `london/data/processed/candidate_datasets/London-Retrospective/manifest.json`. **No train/validation/test split, training tensor, model output, or forecast score exists in D1–D3.**
