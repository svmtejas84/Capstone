# L1C evidence gaps and supervisor decisions

## Blocking evidence gaps

1. **LAQN historical versions:** acquired final hourly CSVs have interval-start timestamps and R/P at retrieval, but no first-publication or revision timestamps for each consumed value. [Official ratification guidance](https://www.londonair.org.uk/london/asp/datasite.asp?info=rati) makes a same-hour R-as-input assumption invalid. Ask LAQN/ERG/Defra whether timestamped preliminary hourly snapshots, publication logs, API capture archives or version histories exist for 2021–2024; include exact source code, site, QA and value at each release. If unavailable, strict operational pollutant inputs cannot be reconstructed from this archive.
2. **Weather:** UKV CEDA has issue-bearing operational forecasts, but actual sample cycle/step/field/release metadata and 2025 coverage are unverified; access requires registration. ECMWF operational MARS has date/time/step and published schedules, but period-specific release history/licensing and sample access are unverified. **STRICT OPERATIONAL METEOROLOGY NOT YET DEMONSTRATED.**
3. **Physical identities and measurement methods:** site alias/replacement histories, Tier B model/correction dates and the 25-site qualified inclusion policy remain unapproved. Do not set geographic holdouts while aliases could leak.
4. **Rights:** [L1A review](../l1a/licensing_review.md) distinguishes local educational use from API clause 9 third-party sharing, manual CSV applicability, aggregate publication and model/derived output rights. Keep raw LAQN local; obtain written provider interpretation. UKV CEDA is CC BY-NC-SA 4.0 with registration/citation; ECMWF archive access/fees require clarification.

## Decisions requested of the supervisor

- Retain strict operational primary policy. If historical LAQN snapshots cannot be obtained, choose whether to pause London-Full, collect new prospective timestamped snapshots, or separately authorize a **retrospective** study with explicitly different claims. Do not relabel final R archive values as operational.
- Decide whether a documented latency-assumption analysis is scientifically useful as a separate sensitivity; specify conservative lag and period-specific evidence. It cannot replace verified primary inputs without a new authorization.
- Approve a bounded UKV/ECMWF metadata/file sample only after access, licence and ≤2 GiB cap are confirmed; select an institution/user to resolve CEDA/MARS credentials and any fees.
- Adjudicate candidate chronology E versus D/C from masks and weather coverage; approve exact UTC embargo/carry-in and whether 2025 low-R conditions are included.
- Resolve Tier B inclusion, signed-negative policy, source-code/physical-location grouping and fixed geographic evaluation rule before partitions.
- Freeze full-pollutant scientific/unit/QA roles, missingness interface, weather source, architecture input-width/fairness, λ/control grid, baseline/seed/statistics ledger and revised compute budget.
- Approve the separate Bengaluru-matched substudy registration before independent London test access; keep it deferred during L1C.

No L2 engineering, training, baseline fit, independent-test evaluation or final protocol freeze is authorized by this report.
