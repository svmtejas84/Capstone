# London v3: 2025 test with forecast weather instead of ERA5

Addition to the headline 2025 results (`comparisons_test.md`), which use ERA5 reanalysis. Same frozen models, same scored pairs; only the six weather inputs change (archived ECMWF IFS 0.25° via Open-Meteo, per-station mean offset vs ERA5 removed using 2024 data). See `model/forecast_weather.py`.

## MAE (µg/m³) by weather source

| Model | Weather | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---:|---:|---:|---:|---:|
| ridge | ERA5 reanalysis (headline) | 3.169 | 3.453 | 3.988 | 4.355 | 4.558 |
| ridge | latest IFS run (lead 0-6 h) | 3.179 | 3.462 | 3.997 | 4.369 | 4.559 |
| ridge | previous day's IFS run (lead 24-30 h) | 3.165 | 3.452 | 3.995 | 4.368 | 4.552 |
| Bengaluru model | ERA5 reanalysis (headline) | 2.343 | 2.942 | 3.489 | 3.975 | 4.502 |
| Bengaluru model | latest IFS run (lead 0-6 h) | 2.348 | 2.959 | 3.536 | 4.015 | 4.506 |
| Bengaluru model | previous day's IFS run (lead 24-30 h) | 2.354 | 2.958 | 3.528 | 4.014 | 4.513 |
| LightGBM | ERA5 reanalysis (headline) | 2.225 | 2.795 | 3.339 | 3.877 | 4.351 |
| LightGBM | latest IFS run (lead 0-6 h) | 2.226 | 2.825 | 3.377 | 3.919 | 4.344 |
| LightGBM | previous day's IFS run (lead 24-30 h) | 2.223 | 2.818 | 3.372 | 3.909 | 4.335 |
| attention | ERA5 reanalysis (headline) | 2.141 | 2.859 | 3.430 | 3.921 | 4.452 |
| attention | latest IFS run (lead 0-6 h) | 2.147 | 2.869 | 3.468 | 3.946 | 4.461 |
| attention | previous day's IFS run (lead 24-30 h) | 2.152 | 2.872 | 3.468 | 3.944 | 4.465 |
| blend | ERA5 reanalysis (headline) | 2.136 | 2.794 | 3.322 | 3.848 | 4.354 |
| blend | latest IFS run (lead 0-6 h) | 2.142 | 2.803 | 3.351 | 3.876 | 4.351 |
| blend | previous day's IFS run (lead 24-30 h) | 2.146 | 2.805 | 3.349 | 3.871 | 4.348 |

## Change vs ERA5 (forecast minus ERA5; positive = worse with forecasts)

Paired on identical pairs; 7-day block bootstrap CI; sign-flip p, Holm across horizons per model and weather source.

| Model | Weather | h | Δ MAE | % | 95% CI | Holm p | Result |
|---|---|---:|---:|---:|---|---:|---|
| ridge | ifs_stitched | 1 | +0.011 | +0.3% | [+0.004, +0.019] | 0.0350 | ERA5 better |
| ridge | ifs_stitched | 3 | +0.009 | +0.3% | [+0.002, +0.017] | 0.0972 | inconclusive |
| ridge | ifs_stitched | 6 | +0.009 | +0.2% | [+0.002, +0.020] | 0.1479 | inconclusive |
| ridge | ifs_stitched | 12 | +0.014 | +0.3% | [+0.001, +0.030] | 0.1479 | inconclusive |
| ridge | ifs_stitched | 24 | +0.001 | +0.0% | [-0.009, +0.014] | 0.8111 | inconclusive |
| ridge | ifs_day1 | 1 | -0.003 | -0.1% | [-0.012, +0.006] | 0.9781 | inconclusive |
| ridge | ifs_day1 | 3 | -0.001 | -0.0% | [-0.009, +0.008] | 0.9781 | inconclusive |
| ridge | ifs_day1 | 6 | +0.007 | +0.2% | [-0.002, +0.018] | 0.6623 | inconclusive |
| ridge | ifs_day1 | 12 | +0.013 | +0.3% | [-0.002, +0.034] | 0.6079 | inconclusive |
| ridge | ifs_day1 | 24 | -0.006 | -0.1% | [-0.018, +0.007] | 0.9098 | inconclusive |
| Bengaluru model | ifs_stitched | 1 | +0.006 | +0.2% | [-0.006, +0.016] | 0.7239 | inconclusive |
| Bengaluru model | ifs_stitched | 3 | +0.017 | +0.6% | [-0.005, +0.041] | 0.6542 | inconclusive |
| Bengaluru model | ifs_stitched | 6 | +0.047 | +1.3% | [+0.012, +0.083] | 0.0355 | ERA5 better |
| Bengaluru model | ifs_stitched | 12 | +0.040 | +1.0% | [+0.001, +0.075] | 0.2780 | inconclusive |
| Bengaluru model | ifs_stitched | 24 | +0.004 | +0.1% | [-0.018, +0.030] | 0.7239 | inconclusive |
| Bengaluru model | ifs_day1 | 1 | +0.012 | +0.5% | [-0.003, +0.026] | 0.7089 | inconclusive |
| Bengaluru model | ifs_day1 | 3 | +0.016 | +0.5% | [-0.014, +0.050] | 0.7893 | inconclusive |
| Bengaluru model | ifs_day1 | 6 | +0.039 | +1.1% | [-0.013, +0.094] | 0.7089 | inconclusive |
| Bengaluru model | ifs_day1 | 12 | +0.039 | +1.0% | [-0.020, +0.097] | 0.7877 | inconclusive |
| Bengaluru model | ifs_day1 | 24 | +0.011 | +0.3% | [-0.020, +0.051] | 0.7893 | inconclusive |
| LightGBM | ifs_stitched | 1 | +0.001 | +0.0% | [-0.018, +0.014] | 1.0000 | inconclusive |
| LightGBM | ifs_stitched | 3 | +0.031 | +1.1% | [+0.010, +0.051] | 0.0155 | ERA5 better |
| LightGBM | ifs_stitched | 6 | +0.038 | +1.1% | [-0.007, +0.073] | 0.2937 | inconclusive |
| LightGBM | ifs_stitched | 12 | +0.043 | +1.1% | [-0.004, +0.078] | 0.2276 | inconclusive |
| LightGBM | ifs_stitched | 24 | -0.007 | -0.2% | [-0.082, +0.051] | 1.0000 | inconclusive |
| LightGBM | ifs_day1 | 1 | -0.002 | -0.1% | [-0.032, +0.019] | 1.0000 | inconclusive |
| LightGBM | ifs_day1 | 3 | +0.023 | +0.8% | [-0.010, +0.053] | 0.7534 | inconclusive |
| LightGBM | ifs_day1 | 6 | +0.033 | +1.0% | [-0.035, +0.087] | 1.0000 | inconclusive |
| LightGBM | ifs_day1 | 12 | +0.032 | +0.8% | [-0.038, +0.088] | 1.0000 | inconclusive |
| LightGBM | ifs_day1 | 24 | -0.016 | -0.4% | [-0.104, +0.048] | 1.0000 | inconclusive |
| attention | ifs_stitched | 1 | +0.006 | +0.3% | [-0.000, +0.013] | 0.4448 | inconclusive |
| attention | ifs_stitched | 3 | +0.010 | +0.3% | [-0.005, +0.026] | 0.5371 | inconclusive |
| attention | ifs_stitched | 6 | +0.038 | +1.1% | [+0.012, +0.069] | 0.0525 | inconclusive |
| attention | ifs_stitched | 12 | +0.026 | +0.7% | [-0.001, +0.052] | 0.4448 | inconclusive |
| attention | ifs_stitched | 24 | +0.009 | +0.2% | [-0.021, +0.043] | 0.6499 | inconclusive |
| attention | ifs_day1 | 1 | +0.011 | +0.5% | [+0.004, +0.020] | 0.0425 | ERA5 better |
| attention | ifs_day1 | 3 | +0.013 | +0.5% | [-0.006, +0.035] | 0.5927 | inconclusive |
| attention | ifs_day1 | 6 | +0.038 | +1.1% | [-0.006, +0.083] | 0.4456 | inconclusive |
| attention | ifs_day1 | 12 | +0.023 | +0.6% | [-0.024, +0.068] | 0.7835 | inconclusive |
| attention | ifs_day1 | 24 | +0.012 | +0.3% | [-0.026, +0.059] | 0.7835 | inconclusive |
| blend | ifs_stitched | 1 | +0.006 | +0.3% | [+0.000, +0.012] | 0.3690 | inconclusive |
| blend | ifs_stitched | 3 | +0.009 | +0.3% | [-0.006, +0.023] | 0.5303 | inconclusive |
| blend | ifs_stitched | 6 | +0.029 | +0.9% | [-0.006, +0.058] | 0.4156 | inconclusive |
| blend | ifs_stitched | 12 | +0.028 | +0.7% | [-0.005, +0.054] | 0.4156 | inconclusive |
| blend | ifs_stitched | 24 | -0.002 | -0.1% | [-0.045, +0.034] | 0.9030 | inconclusive |
| blend | ifs_day1 | 1 | +0.011 | +0.5% | [+0.004, +0.018] | 0.0445 | ERA5 better |
| blend | ifs_day1 | 3 | +0.011 | +0.4% | [-0.010, +0.028] | 1.0000 | inconclusive |
| blend | ifs_day1 | 6 | +0.028 | +0.8% | [-0.030, +0.073] | 1.0000 | inconclusive |
| blend | ifs_day1 | 12 | +0.023 | +0.6% | [-0.033, +0.068] | 1.0000 | inconclusive |
| blend | ifs_day1 | 24 | -0.005 | -0.1% | [-0.060, +0.042] | 1.0000 | inconclusive |

## Do the 2025 conclusions hold with forecast weather?

A minus B in MAE (µg/m³); each weather source is its own Holm family, as in the headline table.

| Comparison | Weather | 1 h | 3 h | 6 h | 12 h | 24 h |
|---|---|---|---|---|---|---|
| blend_vs_v1 (primary) | era5 | -0.207 (A better) | -0.148 (A better) | -0.167 (A better) | -0.127 (A better) | -0.148 (A better) |
| blend_vs_v1 (primary) | ifs_stitched | -0.207 (A better) | -0.156 (A better) | -0.185 (A better) | -0.139 (A better) | -0.155 (A better) |
| blend_vs_v1 (primary) | ifs_day1 | -0.208 (A better) | -0.153 (A better) | -0.179 (A better) | -0.143 (A better) | -0.165 (A better) |
| v1_vs_ridge | era5 | -0.826 (A better (5/5 seeds better)) | -0.510 (A better (5/5 seeds better)) | -0.499 (A better (5/5 seeds better)) | -0.380 (A better (5/5 seeds better)) | -0.056 (inconclusive (5/5 seeds better)) |
| v1_vs_ridge | ifs_stitched | -0.831 (A better (5/5 seeds better)) | -0.502 (A better (5/5 seeds better)) | -0.462 (A better (5/5 seeds better)) | -0.354 (A better (5/5 seeds better)) | -0.053 (inconclusive (5/5 seeds better)) |
| v1_vs_ridge | ifs_day1 | -0.811 (A better (5/5 seeds better)) | -0.494 (A better (5/5 seeds better)) | -0.467 (A better (5/5 seeds better)) | -0.354 (A better (5/5 seeds better)) | -0.038 (inconclusive (5/5 seeds better)) |
| blend_vs_ridge | era5 | -1.033 (A better (5/5 seeds better)) | -0.659 (A better (5/5 seeds better)) | -0.666 (A better (5/5 seeds better)) | -0.507 (A better (5/5 seeds better)) | -0.204 (A better (5/5 seeds better)) |
| blend_vs_ridge | ifs_stitched | -1.038 (A better (5/5 seeds better)) | -0.658 (A better (5/5 seeds better)) | -0.646 (A better (5/5 seeds better)) | -0.493 (A better (5/5 seeds better)) | -0.208 (A better (5/5 seeds better)) |
| blend_vs_ridge | ifs_day1 | -1.019 (A better (5/5 seeds better)) | -0.647 (A better (5/5 seeds better)) | -0.646 (A better (5/5 seeds better)) | -0.497 (A better (5/5 seeds better)) | -0.203 (A better (5/5 seeds better)) |
| lgbm_vs_v1 | era5 | -0.117 (A better) | -0.148 (A better) | -0.150 (A better) | -0.099 (A better) | -0.151 (A better) |
| lgbm_vs_v1 | ifs_stitched | -0.122 (A better) | -0.134 (A better) | -0.158 (A better) | -0.096 (A better) | -0.163 (A better) |
| lgbm_vs_v1 | ifs_day1 | -0.131 (A better) | -0.140 (A better) | -0.156 (A better) | -0.105 (A better) | -0.178 (A better) |
| attn_vs_v1 | era5 | -0.201 (A better) | -0.084 (A better) | -0.059 (inconclusive) | -0.055 (inconclusive) | -0.049 (A better) |
| attn_vs_v1 | ifs_stitched | -0.201 (A better) | -0.091 (A better) | -0.067 (inconclusive) | -0.069 (inconclusive) | -0.045 (inconclusive) |
| attn_vs_v1 | ifs_day1 | -0.202 (A better) | -0.086 (A better) | -0.061 (inconclusive) | -0.070 (inconclusive) | -0.048 (inconclusive) |
