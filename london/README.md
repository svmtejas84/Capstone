# London independent replication

This workspace contains only London Gate L0 eligibility work. No forecasting protocol, model fitting, or test evaluation is authorized here.

Run `python london/scripts/l0_laqn_inventory.py fetch` and `python london/scripts/l0_laqn_inventory.py fetch-details` to resume official LAQN acquisition, then `python london/scripts/l0_laqn_inventory.py report` to rebuild the station-hour inventory from saved immutable responses. Raw API responses are local evidence and excluded from Git.

The historical screen is observed hourly PM2.5 during 2022–2025, with at least 17,520 distinct valid hours (two years of hourly observations), confirmed reference/equivalent instrumentation, stable identity and no duplicate provider count. Thirty stations is a historical target, not a stopping threshold. Unknown metadata never implies eligibility.
