#!/usr/bin/env python3
"""Process verified LAQN hourly weather CSVs as retrospective observations."""
import csv
import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = (ROOT / "results/data_engineering/laqn_weather_core_manifest.csv",
             ROOT / "results/data_engineering/laqn_weather_gapfill_manifest.csv")
OUT = ROOT / "results/data_engineering/laqn_weather_processed_manifest.csv"
DEST = ROOT / "data/processed/meteorology/observations/laqn"
NAMES = {"WSPD": "wind_speed", "WDIR": "wind_direction", "TMP": "air_temperature",
         "RHUM": "relative_humidity", "BP": "barometric_pressure",
         "RAIN": "rainfall", "SOLR": "solar_radiation"}


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024*1024), b""):
            h.update(b)
    return h.hexdigest()


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def run():
    import pandas as pd
    rows = [r for manifest in MANIFESTS if manifest.exists() for r in read(manifest)]
    out = []
    for r in rows:
        if r["status"] not in ("SAVED", "CACHED"):
            continue
        src = ROOT / r["local_path"]
        if sha(src) != r["sha256"]:
            raise ValueError("raw weather hash mismatch: " + r["request_id"])
        frame = pd.read_csv(src, dtype=str, keep_default_na=False)
        if len(frame) != int(r["csv_rows"]):
            raise ValueError("raw weather row count mismatch")
        frame = frame[frame.Value.ne("")].copy().reset_index(drop=True)
        if len(frame) != int(r["numeric_rows"]):
            raise ValueError("numeric weather row count mismatch")
        if frame.empty:
            continue
        frame["utc_timestamp"] = pd.to_datetime(frame.ReadingDateTime, format="%d/%m/%Y %H:%M", utc=True)
        if frame.duplicated(["Site", "Species", "utc_timestamp"]).any():
            raise ValueError("duplicate site/weather/hour")
        frame["measurement_value"] = pd.to_numeric(frame.Value, errors="raise")
        data = pd.DataFrame({"source_site_code": frame.Site, "source_variable_code": frame.Species,
            "standard_name": frame.Species.map(NAMES), "measurement_interval_start_utc": frame.utc_timestamp,
            "measurement_interval_end_utc": frame.utc_timestamp + pd.Timedelta(hours=1),
            "measurement_value": frame.measurement_value, "original_value_text": frame.Value,
            "original_unit": frame.Units, "qa_status_at_archive_retrieval": frame["Provisional or Ratified"],
            "first_publication_utc": pd.NaT, "temporal_information_class": "RETROSPECTIVE_FINAL_ARCHIVE",
            "wind_from_convention_verified": False, "source_request_id": r["request_id"],
            "source_file_sha256": r["sha256"], "source_provider": "LAQN"})
        if data.standard_name.isna().any():
            raise ValueError("unknown weather source code")
        dest = DEST / f"year={frame.utc_timestamp.dt.year.iloc[0]}" / f"site={r['site_code']}" / (r["request_id"]+".parquet")
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            tmp = dest.with_name(dest.name+".part")
            data.to_parquet(tmp, index=False, compression="zstd")
            os.link(tmp, dest); tmp.unlink()
        out.append({"source_request_id": r["request_id"], "source_raw_path": r["local_path"],
            "source_sha256": r["sha256"], "local_path": str(dest.relative_to(ROOT)),
            "rows": len(data), "qa_R": int(data.qa_status_at_archive_retrieval.eq("R").sum()),
            "qa_P": int(data.qa_status_at_archive_retrieval.eq("P").sum()),
            "bytes": dest.stat().st_size, "sha256": sha(dest),
            "filter_rule": "finite numeric source weather only; hourly interval start; no operational publication time or wind FROM proof"})
        if len(out) % 25 == 0:
            print("processed", len(out), "numeric weather files", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        if not out:
            f.write("source_request_id,local_path,rows\n")
        else:
            w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
            w.writeheader(); w.writerows(out)
    print("processed", len(out), "numeric weather files;", sum(x["rows"] for x in out), "rows")


if __name__ == "__main__":
    run()
