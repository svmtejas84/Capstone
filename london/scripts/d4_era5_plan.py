#!/usr/bin/env python3
"""Produce a bounded CDS ERA5 request plan without requesting any data.

The request JSON is a candidate until an authenticated small sample confirms
the current CDS form/API syntax and the returned GRIB metadata.
"""
import calendar
import csv
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/d4_meteorology"
DATASET = "reanalysis-era5-single-levels"
AREA = (51.85, -0.75, 51.15, 0.50)  # N,W,S,E; all 158 catalogue sites + ~20 km buffer
VARIABLES = (
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
    "2m_temperature",
    "2m_dewpoint_temperature",
    "surface_pressure",
    "total_precipitation",
)
HOURS = tuple(f"{hour:02d}:00" for hour in range(24))
SAMPLES = ((2022, 1, 15), (2023, 7, 15))


def station_bounds():
    path = ROOT / "results/l1a/station_identity_register.csv"
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    points = [(float(row["latitude"]), float(row["longitude"])) for row in rows]
    return len(rows), (min(lat for lat, _ in points), max(lat for lat, _ in points),
                       min(lon for _, lon in points), max(lon for _, lon in points))


def request(year, month, day=None):
    days = [day] if day is not None else range(1, calendar.monthrange(year, month)[1] + 1)
    return {
        "product_type": ["reanalysis"],
        "variable": list(VARIABLES),
        "year": [str(year)],
        "month": [f"{month:02d}"],
        "day": [f"{date:02d}" for date in days],
        "time": list(HOURS),
        "area": list(AREA),
        "data_format": "grib",
        "download_format": "unarchived",
    }


def estimated_bytes():
    # Deliberately conservative grid-point envelope before CDS cropping is
    # tested. Six requested fields; GRIB packing/metadata may differ greatly.
    n_lat = math.ceil((AREA[0] - AREA[2]) / 0.25) + 2
    n_lon = math.ceil((AREA[3] - AREA[1]) / 0.25) + 2
    hours = sum((366 if calendar.isleap(y) else 365) * 24 for y in range(2021, 2025))
    numeric_float32_bytes = hours * len(VARIABLES) * n_lat * n_lon * 4
    return {"grid_point_envelope": n_lat * n_lon, "hours": hours,
            "float32_numeric_bytes": numeric_float32_bytes,
            "planning_upper_bytes": numeric_float32_bytes * 5,
            "planning_cap_bytes": 1_073_741_824}


def plan():
    count, bounds = station_bounds()
    south, north, west, east = bounds
    if count != 158 or not (AREA[0] >= north and AREA[2] <= south and AREA[1] <= west and AREA[3] >= east):
        raise ValueError("catalogue station coordinates no longer fit planned ERA5 area")
    rows = []
    for year, month, day in SAMPLES:
        rid = f"sample_{year}{month:02d}{day:02d}"
        rows.append({"request_id": rid, "kind": "SAMPLE", "dataset": DATASET,
                     "year": year, "month": month, "utc_days": 1,
                     "request_json": json.dumps(request(year, month, day), separators=(",", ":")),
                     "target_path": f"data/raw/meteorology/reanalysis/cds_era5_single_levels/sample/{rid}.grib",
                     "status": "BLOCKED_CDS_AUTH", "bytes": "", "sha256": "", "retrieved_utc": "",
                     "note": "candidate API request; must be verified against live CDS sample and accepted licence"})
    for year in range(2021, 2025):
        for month in range(1, 13):
            rid = f"era5_{year}{month:02d}"
            rows.append({"request_id": rid, "kind": "MONTH", "dataset": DATASET,
                         "year": year, "month": month, "utc_days": calendar.monthrange(year, month)[1],
                         "request_json": json.dumps(request(year, month), separators=(",", ":")),
                         "target_path": f"data/raw/meteorology/reanalysis/cds_era5_single_levels/year={year}/{rid}.grib",
                         "status": "BLOCKED_SAMPLE_GATE", "bytes": "", "sha256": "", "retrieved_utc": "",
                         "note": "one sequential request per month after authenticated sample, GRIB inspection and volume check"})
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "cds_era5_request_plan.csv"
    if target.exists():
        with target.open(newline="") as handle:
            prior = {row["request_id"]: row for row in csv.DictReader(handle)}
        if set(prior) != {row["request_id"] for row in rows}:
            raise ValueError("existing request set changed; create a new plan version instead")
        for row in rows:
            old = prior.get(row["request_id"])
            if old:
                if old["request_json"] != row["request_json"] or old["target_path"] != row["target_path"]:
                    raise ValueError("existing request changed; create a new plan version instead")
                for key in ("status", "bytes", "sha256", "retrieved_utc", "note"):
                    row[key] = old[key]
    with target.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} requests: {len(SAMPLES)} samples and 48 months; area N,W,S,E={AREA}")
    print(json.dumps(estimated_bytes(), sort_keys=True))
    print("CDS credential file:", "present" if Path.home().joinpath(".cdsapirc").is_file() else "absent")
    print("CDS API environment token:", "present" if os.environ.get("CDSAPI_KEY") else "absent")


if __name__ == "__main__":
    plan()
