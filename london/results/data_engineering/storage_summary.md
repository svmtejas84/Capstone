# D1–D3 storage and resource summary

All figures below are physical directory sizes from `du -sb` on 2026-11-21; compatibility symlinks are not counted as second copies. The filesystem had approximately **90 GiB free** after acquisition and processing, with approximately **121 GiB available RAM** at recovery. No bulk UKV/ECMWF/MIDAS archive was downloaded.

| Location under `london/` | Physical bytes | Content |
| --- | ---: | --- |
| `data/raw/air_quality/` | 2,658,407,221 | Historical LAQN source CSV, partial 2026, prior PM25 QA/API copies. |
| `data/raw/meteorology/` | 118,000,041 | LAQN weather CSV, including sample/screen/core/gap-fill, and seven ERA5-Land JSON extracts. |
| `data/raw/dem/` | 64,083,446 | Original Copernicus DSM tiles and GLA boundary metadata. |
| `data/raw/metadata/` | 16,330,791 | Prior authoritative quality/instrument source documents. |
| `data/processed/air_quality/` | 1,253,329,342 | Original observed-only Parquet plus standardized copies. |
| `data/processed/meteorology/` | 8,697,725 | Source-specific LAQN weather and partial ERA5-Land Parquet. |
| `data/processed/static/` | 12,249,048 | DSM clip and station elevation table. |
| `data/processed/integrated/` | 21,664,570 | Four retrospective station-hour partitions. |
| `data/processed/candidate_datasets/` | 12,359 | Versioned retrospective view manifest. |

The seven Open-Meteo raw files total 17,215,532 bytes. Their annual request plan would have been larger than the sample, but the provider returned HTTP 429 before a reliable transfer-volume estimate could be validated. The LAQN weather core plus quarterly replacements total 99,851,773 raw bytes (excluding separately retained sample/screen probes); 51 numeric Parquet partitions use 6,952,152 bytes. These numbers are acquisition evidence, not approval for further bulk weather transfers.

Large source and analytical data remain ignored by Git. Reports, small manifests, scripts and tests only are committed. Raw LAQN redistribution is unresolved; no raw records are published in this repository.
