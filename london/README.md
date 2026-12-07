# London independent replication

London tests the Bengaluru ST-PIGNN forecaster on a rich, independent network (LAQN ratified PM2.5, PM10, NO2 and ERA5 weather), with a clean, once-only test year.

**Status (7 December 2026): complete.**
* Protocol v1 (21 stations, test 2024): the Bengaluru model beats ridge at every horizon; graph, daily lag and wind penalty inconclusive.
* Protocol v2 (post-test 2024): LightGBM and cross-station attention candidates.
* Protocol v3 (42 stations, train 2021–23, validate 2024, **2025 scored once**): a LightGBM + attention blend beats the Bengaluru model at every horizon by 3–9%; the Bengaluru model beats ridge at 1–12 h. Forecast weather instead of ERA5 costs at most about 1%. Explainability: every model relies mainly on the station's own recent PM2.5.

Start here: `logs/RESUME.md` (state and commands), `docs/LONDON_PROTOCOL_V3.md` (plan and outcome), `notebooks/03_london_all_data.ipynb` (walk-through with results), `results/protocol_v3/` (tables). The whole project is summarised in `../CAPSTONE_PROJECT_RECORD.md`.

Raw LAQN observations and DEM rasters stay local under ignored `data/raw/`; processed arrays and model weights under ignored `data/processed/`. Manifests, scripts, tests, results and logs are versioned. The earlier data-gate notes (L0–L1C, D1–D4) remain in `results/` and `logs/`.
