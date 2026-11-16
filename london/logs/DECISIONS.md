# Decisions

- 2026-11-16 supervisor amendment: The historical 30-station target is not a hard stop. Retain two years of observed hourly PM2.5 and reference/equivalent instrumentation. Do not relax other criteria or enter L1 without supervisor review.
- Count only observed unique site-hours; absent, nonnumeric and duplicated timestamps are not imputed into eligibility. API values have no per-hour quality flag in the inspected response; classify unconfirmed quality as UNKNOWN.
- The provisional coverage screen counts finite nonnegative values; negative numeric values are reported separately because provider guidance on their valid-hour status has not been established. Including them does not change the 35-site two-year coverage candidate count. This is not an instrument-quality decision.
- LAQN and Defra ALN/AURN overlap according to Defra. Do not add their site counts without an identity crosswalk.
- 2026-11-16 L0 evidence decision: 35 sites pass the observed-hour coverage screen, but historical method settings and hour-level quality/ratification are unresolved. Eligible count stays UNKNOWN. Do not trigger the fewer-than-30 or at-least-30 supervisor branch on the candidate count.
