#!/usr/bin/env python3
"""Create restartable observed-only Parquet copies of verified LAQN hourly CSVs."""
import csv
import hashlib
import os
from collections import defaultdict
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/historical_acquisition"
DEST = ROOT / "data/processed/hourly_pollutants/source=laqn"


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()


def convert():
    manifest = [r for r in read(OUT / "acquisition_manifest.csv") if r["status"] == "SAVED"]
    source = read(OUT / "source_inventory.csv")
    label_codes = defaultdict(dict)
    expected = defaultdict(int)
    for r in source:
        label_codes[r["request_id"]][r["source_species_label"]] = r["source_species_code"]
        expected[r["request_id"]] += int(r["observed_rows"])
    all_parts = []
    for i, r in enumerate(manifest, 1):
        src = ROOT / r["local_path"]
        if sha(src) != r["sha256"]:
            raise ValueError(f"source checksum mismatch: {src}")
        mapping = label_codes[r["request_id"]]
        for chunk_index, frame in enumerate(pd.read_csv(src, dtype=str, keep_default_na=False, chunksize=200000)):
            frame = frame[frame["Value"].ne("")].copy()
            if frame.empty:
                continue
            frame["source_species_code"] = frame["Species"].map(mapping)
            if frame["source_species_code"].isna().any():
                raise ValueError(f"unknown species label in {src}")
            frame["utc_timestamp"] = pd.to_datetime(frame["ReadingDateTime"], format="%d/%m/%Y %H:%M", utc=True)
            frame["year"] = frame["utc_timestamp"].dt.year
            if not frame["year"].between(2016, 2025).all():
                raise ValueError(f"out-of-window timestamps in {src}")
            for (year, code), group in frame.groupby(["year", "source_species_code"], sort=True):
                path = DEST / f"species={code}" / f"year={year}" / f"{r['request_id']}_chunk{chunk_index:03d}.parquet"
                if not path.exists():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    data = pd.DataFrame({
                        "source_station_id": group["Site"],
                        "canonical_station_id": "",  # physical replacement-site mapping not protocol-approved
                        "source_species_code": group["source_species_code"],
                        "source_species_label": group["Species"],
                        "utc_timestamp": group["utc_timestamp"],
                        "source_timestamp_text": group["ReadingDateTime"],
                        "original_value_text": group["Value"],
                        "original_unit": group["Units"],
                        "qa_status": group["Provisional or Ratified"],
                        "temporal_resolution": "hourly",
                        "source_request_id": r["request_id"],
                        "source_file": r["local_path"],
                        "source_file_sha256": r["sha256"],
                    })
                    temp = path.with_suffix(".parquet.part")
                    data.to_parquet(temp, engine="pyarrow", compression="zstd", index=False)
                    os.replace(temp, path)
                all_parts.append({"request_id": r["request_id"], "source_species_code": code, "year": year,
                                  "local_path": str(path.relative_to(ROOT)), "rows": pq.ParquetFile(path).metadata.num_rows,
                                  "bytes": path.stat().st_size, "sha256": sha(path),
                                  "data_source": r["local_path"],
                                  "filter_rule": "finite numeric original Value only; no imputation or unit conversion; source GMT interpreted UTC"})
        if i % 20 == 0 or i == len(manifest):
            print("Parquet sources", i, len(manifest), flush=True)
    actual = defaultdict(int)
    for part in all_parts:
        actual[part["request_id"]] += part["rows"]
    bad = {rid: (expected[rid], actual[rid]) for rid in expected if expected[rid] != actual[rid]}
    if bad:
        raise RuntimeError(f"Parquet/raw observation reconciliation failed: {list(bad.items())[:5]}")
    path = OUT / "processed_parquet_manifest.csv"
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_parts[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(all_parts)
    print("Parquet parts", len(all_parts), "observed rows", sum(x["rows"] for x in all_parts), flush=True)


def convert_partial_2026():
    manifest = read(ROOT / "results/historical_acquisition/partial_2026_manifest.csv")
    coverage = read(ROOT / "results/historical_acquisition/partial_2026_coverage.csv")
    labels = defaultdict(dict)
    expected = defaultdict(int)
    for r in coverage:
        rid = Path(r["data_source"]).stem
        labels[rid][r["source_species_label"]] = r["source_species_code"]
        expected[rid] += int(r["observed_rows"])
    parts = []
    for i, r in enumerate(manifest, 1):
        if r["status"] != "SAVED":
            raise RuntimeError("2026 partial archive manifest incomplete")
        src = ROOT / r["local_path"]
        if sha(src) != r["sha256"]:
            raise ValueError(f"2026 source checksum mismatch: {src}")
        rid = Path(r["local_path"]).stem
        for chunk_index, frame in enumerate(pd.read_csv(src, dtype=str, keep_default_na=False, chunksize=200000)):
            frame = frame[frame["Value"].ne("")].copy()
            if frame.empty:
                continue
            frame["source_species_code"] = frame["Species"].map(labels[rid])
            if frame["source_species_code"].isna().any():
                raise ValueError(f"unknown 2026 species label in {src}")
            frame["utc_timestamp"] = pd.to_datetime(frame["ReadingDateTime"], format="%d/%m/%Y %H:%M", utc=True)
            if not (frame["utc_timestamp"].ge(pd.Timestamp("2026-01-01", tz="UTC")) &
                    frame["utc_timestamp"].le(pd.Timestamp("2026-10-31 23:00", tz="UTC"))).all():
                raise ValueError(f"timestamp outside 2026 partial window: {src}")
            for code, group in frame.groupby("source_species_code", sort=True):
                path = DEST / f"species={code}" / "year=2026" / "partial" / f"{rid}_chunk{chunk_index:03d}.parquet"
                if not path.exists():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    data = pd.DataFrame({
                        "source_station_id": group["Site"], "canonical_station_id": "",
                        "source_species_code": group["source_species_code"],
                        "source_species_label": group["Species"], "utc_timestamp": group["utc_timestamp"],
                        "source_timestamp_text": group["ReadingDateTime"], "original_value_text": group["Value"],
                        "original_unit": group["Units"], "qa_status": group["Provisional or Ratified"],
                        "temporal_resolution": "hourly", "source_request_id": rid,
                        "source_file": r["local_path"], "source_file_sha256": r["sha256"],
                    })
                    temp = path.with_suffix(".parquet.part")
                    data.to_parquet(temp, engine="pyarrow", compression="zstd", index=False)
                    os.replace(temp, path)
                parts.append({"request_id": rid, "source_species_code": code, "year": 2026,
                              "local_path": str(path.relative_to(ROOT)), "rows": pq.ParquetFile(path).metadata.num_rows,
                              "bytes": path.stat().st_size, "sha256": sha(path), "data_source": r["local_path"],
                              "filter_rule": "finite numeric original Value only; Jan-Oct 2026 partial; no imputation or unit conversion"})
        if i % 20 == 0 or i == len(manifest):
            print("2026 partial Parquet sources", i, len(manifest), flush=True)
    actual = defaultdict(int)
    for part in parts:
        actual[part["request_id"]] += part["rows"]
    bad = {rid: (expected[rid], actual[rid]) for rid in expected if expected[rid] != actual[rid]}
    if bad:
        raise RuntimeError(f"2026 Parquet/raw row mismatch: {list(bad.items())[:5]}")
    with (OUT / "partial_2026_parquet_manifest.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(parts[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(parts)
    print("2026 partial Parquet parts", len(parts), "observed rows", sum(x["rows"] for x in parts), flush=True)


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=("ten-year", "partial-2026", "all"), nargs="?", default="all")
    a = p.parse_args()
    if a.action in ("ten-year", "all"):
        convert()
    if a.action in ("partial-2026", "all"):
        convert_partial_2026()
