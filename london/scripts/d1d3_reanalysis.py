#!/usr/bin/env python3
"""Bounded Open-Meteo ERA5-Land point-extract acquisition and processing.

Open-Meteo serves a derived ERA5-Land retrospective API view; these files are
not original CDS GRIB and are never labelled operational forecasts.
"""
import argparse
import csv
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

import requests

ROOT = Path(__file__).resolve().parents[1]
STATIONS = ROOT / "results/l1a/station_identity_register.csv"
OUT = ROOT / "results/data_engineering/open_meteo_era5_land_manifest.csv"
PROCESSED = ROOT / "results/data_engineering/open_meteo_era5_land_processed_manifest.csv"
RAW = ROOT / "data/raw/meteorology/reanalysis/open_meteo_era5_land"
PARQUET = ROOT / "data/processed/meteorology/reanalysis/open_meteo_era5_land"
LOG = ROOT / "logs/runs/d1d3_reanalysis.jsonl"
BASE = "https://archive-api.open-meteo.com/v1/archive"
FIELDS = ("temperature_2m", "relative_humidity_2m", "dew_point_2m", "precipitation",
          "surface_pressure", "wind_speed_10m", "wind_direction_10m", "wind_gusts_10m")
YEARS = (2021, 2022, 2023, 2024)
BATCH = 5
CAP = 500_000_000


def hash_file(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)


def coordinates():
    rows = read_csv(STATIONS)
    points = {}
    for r in rows:
        if r["latitude"] and r["longitude"]:
            key = r["provisional_coordinate_location_id"]
            points[key] = (float(r["latitude"]), float(r["longitude"]))
    return sorted(points.items())


def plan():
    points = coordinates()
    rows = []
    for year in YEARS:
        for i in range(0, len(points), BATCH):
            group = points[i:i+BATCH]
            batch = i//BATCH + 1
            rid = f"era5_land_{year}_batch{batch:03d}"
            params = {"latitude": ",".join(f"{p[0]:.8f}" for _, p in group),
                      "longitude": ",".join(f"{p[1]:.8f}" for _, p in group),
                      "start_date": f"{year}-01-01", "end_date": f"{year}-12-31",
                      "hourly": ",".join(FIELDS), "models": "era5_land", "timezone": "UTC",
                      "wind_speed_unit": "ms", "temperature_unit": "celsius",
                      "precipitation_unit": "mm", "cell_selection": "nearest"}
            rows.append({"request_id": rid, "provider": "Open-Meteo", "underlying_product": "ERA5-Land",
                         "information_class": "RETROSPECTIVE_REANALYSIS", "product_version": "Open-Meteo historical API model=era5_land; retrieval date in manifest",
                         "year": year, "coordinate_keys": "|".join(k for k, _ in group),
                         "requested_latitudes": "|".join(f"{p[0]:.8f}" for _, p in group),
                         "requested_longitudes": "|".join(f"{p[1]:.8f}" for _, p in group),
                         "url": BASE + "?" + urlencode(params),
                         "local_path": str((RAW / f"year={year}" / (rid+".json")).relative_to(ROOT)),
                         "status": "PLANNED", "bytes": "", "sha256": "", "retrieved_utc": "",
                         "locations": "", "hours_per_location": "", "field_nonnull_counts": "", "error": "",
                         "licence": "Open-Meteo free noncommercial CC BY 4.0 with attribution; source Copernicus C3S"})
    return rows


def inspect(data, row):
    obj = json.loads(data)
    items = obj if isinstance(obj, list) else [obj]
    expected = len(row["coordinate_keys"].split("|"))
    if len(items) != expected:
        raise ValueError(f"expected {expected} locations, got {len(items)}")
    year = int(row["year"])
    expected_hours = 8784 if year == 2024 else 8760
    field_counts = {field: 0 for field in FIELDS}
    for item in items:
        if item.get("utc_offset_seconds") != 0 or "hourly" not in item or "hourly_units" not in item:
            raise ValueError("non-UTC or absent hourly metadata")
        times = item["hourly"].get("time", [])
        if len(times) != expected_hours or times[0] != f"{year}-01-01T00:00" or times[-1] != f"{year}-12-31T23:00":
            raise ValueError("incomplete annual UTC hourly timeline")
        if len(set(times)) != expected_hours:
            raise ValueError("duplicate UTC time")
        for field in FIELDS:
            if field not in item["hourly"] or len(item["hourly"][field]) != expected_hours or field not in item["hourly_units"]:
                raise ValueError(f"missing/incomplete {field}")
            field_counts[field] += sum(value is not None for value in item["hourly"][field])
    return expected, expected_hours, field_counts


def fetch():
    rows = plan()
    prior = {r["request_id"]: r for r in read_csv(OUT)} if OUT.exists() else {}
    total = 0
    rate_limited = False
    for row in rows:
        if rate_limited:
            row["status"] = "DEFERRED_RATE_LIMIT"
            continue
        path = ROOT / row["local_path"]
        if path.exists():
            data = path.read_bytes()
            if row["request_id"] in prior and prior[row["request_id"]]["sha256"] and hash_file(path) != prior[row["request_id"]]["sha256"]:
                raise ValueError("cached raw hash mismatch: " + row["request_id"])
            status = "CACHED"
        else:
            err = None
            for attempt in range(3):
                try:
                    response = requests.get(row["url"], timeout=90, headers={"User-Agent": "ST-PIGNN-London-D1D3/1.0"})
                    if response.status_code == 429:
                        raise RuntimeError("HTTP 429; stop this run and respect provider limit")
                    response.raise_for_status()
                    data = response.content
                    inspect(data, row)
                    if total + len(data) > CAP or len(data) > 10_000_000:
                        raise ValueError("bounded raw byte cap exceeded")
                    err = None
                    break
                except RuntimeError as e:
                    err = e
                    break
                except (requests.RequestException, ValueError) as e:
                    err = e
                    if attempt < 2:
                        time.sleep(2**attempt)
            if err:
                row["status"] = "FAILED"; row["error"] = repr(err)[:250]
                print("FAILED", row["request_id"], row["error"], flush=True)
                if "HTTP 429" in str(err):
                    rate_limited = True
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + ".part")
            with tmp.open("wb") as f:
                f.write(data); f.flush(); os.fsync(f.fileno())
            os.link(tmp, path); tmp.unlink()
            status = "SAVED"
            time.sleep(0.25)
        locs, hours, counts = inspect(data, row)
        total += len(data)
        row.update(status=status, bytes=len(data), sha256=hash_file(path),
                   retrieved_utc=datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
                   locations=locs, hours_per_location=hours, field_nonnull_counts=json.dumps(counts, sort_keys=True))
        print(status, row["request_id"], len(data), flush=True)
        write_csv(OUT, rows)
    write_csv(OUT, rows)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "requests": len(rows),
                            "saved": sum(r["status"] in ("SAVED", "CACHED") for r in rows), "bytes": total})+"\n")
    print("summary", len(rows), "requests,", total, "bytes")


def audit_existing():
    rows = plan()
    for row in rows:
        path = ROOT / row["local_path"]
        if not path.exists():
            row["status"] = "NOT_ACQUIRED"
            continue
        data = path.read_bytes()
        locs, hours, counts = inspect(data, row)
        row.update(status="SAVED", bytes=len(data), sha256=hash_file(path),
                   retrieved_utc=datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
                   locations=locs, hours_per_location=hours, field_nonnull_counts=json.dumps(counts, sort_keys=True))
    write_csv(OUT, rows)
    print("audited", sum(r["status"] == "SAVED" for r in rows), "saved of", len(rows), "raw files")


def process():
    import pandas as pd
    rows = read_csv(OUT)
    out = []
    for row in rows:
        if row["status"] not in ("SAVED", "CACHED"):
            continue
        src = ROOT / row["local_path"]
        if hash_file(src) != row["sha256"]:
            raise ValueError("raw source hash mismatch: " + row["request_id"])
        data = src.read_bytes()
        inspect(data, row)
        items = json.loads(data)
        if not isinstance(items, list): items = [items]
        frames = []
        for key, request_lat, request_lon, item in zip(row["coordinate_keys"].split("|"),
                row["requested_latitudes"].split("|"), row["requested_longitudes"].split("|"), items):
            hours = item["hourly"]
            frame = pd.DataFrame({"coordinate_location_id": key, "utc_timestamp": pd.to_datetime(hours["time"], utc=True),
                                  "requested_latitude": float(request_lat), "requested_longitude": float(request_lon),
                                  "grid_latitude": item["latitude"], "grid_longitude": item["longitude"],
                                  "grid_elevation_m": item.get("elevation"),
                                  "source_request_id": row["request_id"], "source_file_sha256": row["sha256"],
                                  "provider": "Open-Meteo", "underlying_product": "ERA5-Land",
                                  "information_class": "RETROSPECTIVE_REANALYSIS",
                                  "publication_utc": pd.NaT})
            for field in FIELDS:
                frame[field] = pd.to_numeric(hours[field], errors="coerce")
                frame[field+"_unit"] = item["hourly_units"][field]
                frame[field+"_observed_in_source"] = frame[field].notna()
            frames.append(frame)
        dest = PARQUET / f"year={row['year']}" / (row["request_id"]+".parquet")
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            tmp = dest.with_name(dest.name + ".part")
            pd.concat(frames, ignore_index=True).to_parquet(tmp, index=False, compression="zstd")
            os.link(tmp, dest); tmp.unlink()
        out.append({"source_request_id": row["request_id"], "source_raw_path": row["local_path"],
                    "source_sha256": row["sha256"], "local_path": str(dest.relative_to(ROOT)),
                    "rows": sum(len(f) for f in frames), "bytes": dest.stat().st_size,
                    "sha256": hash_file(dest), "information_class": "RETROSPECTIVE_REANALYSIS",
                    "filter_rule": "eight requested API field columns and hourly UTC times; unsupported ERA5-Land fields remain null; no interpolation or operational availability claim"})
        print("PROCESSED", row["request_id"], out[-1]["rows"], flush=True)
    write_csv(PROCESSED, out)
    print("summary", len(out), "files,", sum(int(r["rows"]) for r in out), "coordinate-hours")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=("plan", "fetch", "audit", "process"))
    args = p.parse_args()
    if args.command == "plan":
        rows = plan()
        print(len(rows), "requests", len(coordinates()), "unique metadata coordinates", 4, "years", "cap", CAP)
    elif args.command == "fetch": fetch()
    elif args.command == "audit": audit_existing()
    else: process()
