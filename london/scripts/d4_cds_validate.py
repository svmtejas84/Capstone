#!/usr/bin/env python3
"""Validate native GRIB units, UTC hours, fields and grid for CDS ERA5 samples."""
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "results/d4_meteorology/cds_era5_request_plan.csv"
OUT = ROOT / "results/d4_meteorology/sample_validation.json"
EXPECTED = {
    "10u": ("m s**-1", -100.0, 100.0),
    "10v": ("m s**-1", -100.0, 100.0),
    "2t": ("K", 180.0, 330.0),
    "2d": ("K", 180.0, 330.0),
    "sp": ("Pa", 70000.0, 110000.0),
    "tp": ("m", -0.000001, 1.0),
}


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(a))


def inspect_sample(row):
    import eccodes
    path = ROOT / row["target_path"]
    if not path.exists() or sha(path) != row["sha256"]:
        raise ValueError("source sample missing or SHA-256 mismatch: " + row["request_id"])
    year, month = int(row["year"]), int(row["month"])
    requested_day = json.loads(row["request_json"])["day"][0]
    day = datetime(year, month, int(requested_day), tzinfo=timezone.utc)
    expected_hours = {day + timedelta(hours=h) for h in range(24)}
    seen, counts, ranges, steps, units = set(), Counter(), defaultdict(list), defaultdict(set), defaultdict(set)
    grid = None
    with path.open("rb") as handle:
        while True:
            gid = eccodes.codes_grib_new_from_file(handle)
            if gid is None:
                break
            try:
                code = eccodes.codes_get(gid, "shortName")
                unit = eccodes.codes_get(gid, "units")
                if code not in EXPECTED or unit != EXPECTED[code][0]:
                    raise ValueError(f"unexpected native GRIB field/unit {code}/{unit}")
                valid = datetime.strptime(str(eccodes.codes_get(gid, "validityDate")) +
                    f"{eccodes.codes_get(gid, 'validityTime'):04d}", "%Y%m%d%H%M").replace(tzinfo=timezone.utc)
                key = (code, valid)
                if valid not in expected_hours or key in seen:
                    raise ValueError("duplicate or outside-sample valid time")
                seen.add(key); counts[code] += 1; units[code].add(unit)
                steps[code].add(int(eccodes.codes_get(gid, "step")))
                if int(eccodes.codes_get(gid, "numberOfMissing")):
                    raise ValueError("missing grid cells in source sample")
                values = eccodes.codes_get_values(gid)
                lo, hi = float(values.min()), float(values.max())
                if not math.isfinite(lo) or not math.isfinite(hi) or lo < EXPECTED[code][1] or hi > EXPECTED[code][2]:
                    raise ValueError(f"unphysical or nonfinite {code}: {lo}, {hi}")
                ranges[code].append((lo, hi))
                current_grid = (eccodes.codes_get(gid, "gridType"), int(eccodes.codes_get(gid, "Ni")),
                                int(eccodes.codes_get(gid, "Nj")),
                                float(eccodes.codes_get(gid, "iDirectionIncrementInDegrees")),
                                float(eccodes.codes_get(gid, "jDirectionIncrementInDegrees")),
                                tuple(sorted(set(map(float, eccodes.codes_get_array(gid, "latitudes"))))),
                                tuple(sorted(set(map(float, eccodes.codes_get_array(gid, "longitudes"))))))
                if grid is None:
                    grid = current_grid
                elif grid != current_grid:
                    raise ValueError("inconsistent GRIB spatial grid")
            finally:
                eccodes.codes_release(gid)
    if counts != Counter({code: 24 for code in EXPECTED}):
        raise ValueError("sample does not have six fields at every UTC hour: " + str(counts))
    for code in EXPECTED:
        if {valid for field, valid in seen if field == code} != expected_hours:
            raise ValueError("missing UTC hour for " + code)
    if grid[0] != "regular_ll" or grid[3:5] != (0.25, 0.25):
        raise ValueError("unexpected ERA5 source grid")
    with (ROOT / "results/l1a/station_identity_register.csv").open(newline="") as handle:
        stations = list(csv.DictReader(handle))
    distances = [min(haversine_km(float(s["latitude"]), float(s["longitude"]), lat, lon)
                     for lat in grid[5] for lon in grid[6]) for s in stations]
    if len(stations) != 158 or max(distances) > 25:
        raise ValueError("ERA5 grid does not cover all candidate metadata coordinates")
    return {"request_id": row["request_id"], "local_path": row["target_path"],
            "bytes": path.stat().st_size, "sha256": row["sha256"], "utc_hours": 24,
            "variables": {code: {"unit": EXPECTED[code][0], "count": counts[code],
                "min": min(pair[0] for pair in ranges[code]), "max": max(pair[1] for pair in ranges[code]),
                "steps": sorted(steps[code])} for code in EXPECTED},
            "grid": {"type": grid[0], "longitude_cells": grid[1], "latitude_cells": grid[2],
                "degrees_lon": grid[3], "degrees_lat": grid[4], "latitudes": grid[5], "longitudes": grid[6]},
            "station_grid_distance_km": {"max": max(distances), "mean": sum(distances)/len(distances)}}


def run(require_both=True):
    with MANIFEST.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    samples = [row for row in rows if row["kind"] == "SAMPLE"]
    if len(samples) != 2:
        raise RuntimeError("unexpected source sample plan")
    if require_both and any(row["status"] not in ("SAVED", "CACHED") for row in samples):
        raise RuntimeError("both planned source samples must be saved before final validation")
    samples=[row for row in samples if row["status"] in ("SAVED","CACHED")]
    if not samples or (not require_both and samples[0]["request_id"]!="sample_20220115"):
        raise RuntimeError("initial January source sample is required")
    results = [inspect_sample(row) for row in samples]
    if len(results)==2 and results[0]["grid"] != results[1]["grid"]:
        raise ValueError("winter/summer ERA5 spatial grids differ")
    estimated_month = max(result["bytes"] for result in results) * 31 * 3
    result = {"status": ("PASS" if len(results)==2 else "PASS_INITIAL"), "validated_utc": datetime.now(timezone.utc).isoformat(),
              "sample_request_ids": [row["request_id"] for row in samples],
              "estimated_max_month_bytes": estimated_month,
              "source_semantics": "ERA5 retrospective; native ecCodes units; TP is one-hour accumulation ending at validity UTC",
              "samples": results}
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print("PASS", len(results), "samples", "max_station_grid_distance_km", max(x["station_grid_distance_km"]["max"] for x in results),
          "estimated_max_month_bytes", estimated_month)


if __name__ == "__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--initial",action="store_true",help="validate January sample before a single bounded annual pilot")
    args=parser.parse_args()
    run(require_both=not args.initial)
