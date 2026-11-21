#!/usr/bin/env python3
"""Idempotent London analytical copies of archived LAQN observations and DSM samples."""
import argparse
import csv
import hashlib
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HIST = ROOT / "results/historical_acquisition"
OUT = ROOT / "results/data_engineering"
AQ = ROOT / "data/processed/air_quality/standardized/source=laqn"
STATIC = ROOT / "data/processed/static/station_dsm_elevation.parquet"


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024*1024), b""):
            h.update(b)
    return h.hexdigest()


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)


def atomic_parquet(frame, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        return
    tmp = dest.with_name(dest.name + ".part")
    frame.to_parquet(tmp, index=False, compression="zstd")
    os.link(tmp, dest)
    tmp.unlink()


def air_quality():
    import pandas as pd
    identity = {r["source_site_code"]: r for r in read(ROOT / "results/l1a/station_identity_register.csv")}
    names = {r["source_species_code"]: r["scientific_name"] for r in read(ROOT / "results/l1a/pollutant_inventory.csv")}
    items = read(HIST / "processed_parquet_manifest.csv") + read(HIST / "partial_2026_parquet_manifest.csv")
    output = []
    for i, r in enumerate(items, 1):
        src = ROOT / r["local_path"]
        if sha(src) != r["sha256"]:
            raise ValueError("original analytical copy hash changed: " + r["local_path"])
        raw = pd.read_parquet(src).reset_index(drop=True)
        if raw.empty:
            raise ValueError("empty observed-only source part")
        code, year = str(raw.source_species_code.iloc[0]), int(raw.utc_timestamp.dt.year.iloc[0])
        if raw.source_species_code.nunique() != 1 or not raw.utc_timestamp.dt.year.eq(year).all():
            raise ValueError("source part mixes species/years")
        if raw.duplicated(["source_station_id", "source_species_code", "utc_timestamp"]).any():
            raise ValueError("duplicate source site/species/hour inside part")
        values = pd.to_numeric(raw.original_value_text, errors="raise")
        if not values.notna().all():
            raise ValueError("nonnull source values required")
        meta = raw.source_station_id.map(identity)
        frame = pd.DataFrame({
            "source_station_id": raw.source_station_id,
            "physical_location_id": pd.Series([None]*len(raw), dtype="string"),
            "provisional_coordinate_location_id": meta.map(lambda x: x["provisional_coordinate_location_id"] if isinstance(x, dict) else None),
            "source_species_code": code, "scientific_name": names.get(code, code),
            "measurement_interval_start_utc": raw.utc_timestamp,
            "measurement_interval_end_utc": raw.utc_timestamp + pd.Timedelta(hours=1),
            "measurement_value": values.astype("float64"),
            "original_value_text": raw.original_value_text,
            "original_unit": raw.original_unit,
            "harmonized_value": pd.Series([None]*len(raw), dtype="Float64"),
            "harmonized_unit": pd.Series([None]*len(raw), dtype="string"),
            "qa_status_at_archive_retrieval": raw.qa_status,
            "instrument_evidence_tier": meta.map(lambda x: x["measurement_tier"] if isinstance(x, dict) else "UNKNOWN"),
            "first_publication_utc": pd.NaT,
            "temporal_information_class": "RETROSPECTIVE_FINAL_ARCHIVE",
            "source_provider": "LAQN", "source_request_id": raw.source_request_id,
            "source_file": raw.source_file, "source_file_sha256": raw.source_file_sha256,
            "observed_in_source": True,
        })
        dest = AQ / f"species={code}" / f"year={year}" / src.name
        atomic_parquet(frame, dest)
        output.append({"source_processed_path": r["local_path"], "source_sha256": r["sha256"],
                       "local_path": str(dest.relative_to(ROOT)), "source_species_code": code, "year": year,
                       "rows": len(frame), "qa_R": int(frame.qa_status_at_archive_retrieval.eq("R").sum()),
                       "qa_P": int(frame.qa_status_at_archive_retrieval.eq("P").sum()),
                       "negative_rows": int(frame.measurement_value.lt(0).sum()),
                       "bytes": dest.stat().st_size, "sha256": sha(dest),
                       "filter_rule": "all finite source observations; no clipping, imputation or unverified unit conversion; first publication unknown"})
        if i % 250 == 0 or i == len(items):
            write(OUT / "air_quality_standardized_manifest.csv", output)
            print("standardized", i, "/", len(items), "parts", flush=True)
    write(OUT / "air_quality_standardized_manifest.csv", output)
    print("total", len(output), "parts,", sum(int(x["rows"]) for x in output), "rows")


def static():
    import pandas as pd
    rows = read(HIST / "dem_station_elevations.csv")
    frame = pd.DataFrame(rows)
    frame["latitude_wgs84"] = pd.to_numeric(frame.latitude_wgs84, errors="coerce")
    frame["longitude_wgs84"] = pd.to_numeric(frame.longitude_wgs84, errors="coerce")
    frame["surface_elevation_m_egm2008"] = pd.to_numeric(frame.elevation_m_egm2008, errors="coerce")
    frame["source_product"] = "Copernicus GLO-30 Public 2021 DSM"
    frame["horizontal_crs"] = "EPSG:4326"
    frame["vertical_datum"] = "EGM2008"
    frame["native_pixel_degrees_lon"] = 0.0004166667
    frame["native_pixel_degrees_lat"] = 0.0002777778
    frame["missing_elevation"] = frame.surface_elevation_m_egm2008.isna()
    frame["physical_location_id"] = None
    atomic_parquet(frame, STATIC)
    write(OUT / "static_manifest.csv", [{"local_path": str(STATIC.relative_to(ROOT)), "rows": len(frame),
        "missing": int(frame.missing_elevation.sum()), "bytes": STATIC.stat().st_size, "sha256": sha(STATIC),
        "source": "historical_acquisition/dem_station_elevations.csv; Copernicus GLO-30 Public 2021 DSM",
        "filter_rule": "all saved station-coordinate samples; no fill or bare-earth claim"}])
    print("static", len(frame), "stations,", int(frame.missing_elevation.sum()), "missing")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=("air-quality", "static"))
    args = p.parse_args()
    air_quality() if args.command == "air-quality" else static()
