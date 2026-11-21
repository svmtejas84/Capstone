# Wind, UTC and spatial alignment checks

`london/scripts/l1c_integrity.py` implements pure, deterministic checks; `london/tests/test_l1c_integrity.py` passed **4/4** tests. This is geometry/time validation, not a weather-source or forecast validation.

- LAQN hourly GMT/UTC label is the **start** of `[label,label+1 h)`; no same-hour value is considered complete at the label. Unknown first-publication time is ineligible for strict operational input.
- Both forecast cycle issuance and product publication must be ≤ UTC origin. Forecast valid time alone gives no input eligibility.
- For eastward `u=1,v=0`, transport TO is 90° clockwise from true north and meteorological FROM is 270°. For `u=0,v=-1`, TO=180°, FROM=0°. The edge bearing uses great-circle true-north geometry, not a projected-grid mathematical angle.
- The corrected directional mask uses transport TO within **37.5° half-angle**; the boundary is inclusive. There is no new wind-speed threshold. A zero u/v vector has undefined derived direction and is inactive; if a provider reports a finite direction at calm speed, the historical finite-direction rule would still include it pending a documented source convention.
- Missing direction is inactive. Station-to-grid mapping, spatial interpolation, vertical representativeness and provider wind convention remain unvalidated until an actual weather sample is obtained. Do not silently copy the single Bengaluru station-0 wind field or its naive Asia/Kolkata half-hour parsing.

Run: `python -m unittest london.tests.test_l1c_integrity -v`. No Bengaluru file was changed.
