#!/usr/bin/env python3
"""Read-only source verification and compact D1-D3 manifest/coverage audit."""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/data_engineering"
HIST = ROOT / "results/historical_acquisition"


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


def verify_historical():
    checks = []
    accounted = set()
    for name in ("acquisition_manifest.csv", "partial_2026_manifest.csv", "rejected_response_manifest.csv", "dem_source_manifest.csv",
                 "processed_parquet_manifest.csv", "partial_2026_parquet_manifest.csv"):
        for r in read(HIST / name):
            if r.get("status", "SAVED") != "SAVED":
                checks.append((name, r["local_path"], "NOT_SAVED"))
                continue
            p = ROOT / r["local_path"]
            if "raw/historical_laqn" in r["local_path"]:
                accounted.add(p.resolve())
            checks.append((name, r["local_path"], "OK" if p.exists() and sha(p) == r["sha256"] else "MISSING_OR_HASH_MISMATCH"))
    for r in read(HIST / "form_source_manifest.csv"):
        p = ROOT / "data/raw/historical_laqn/forms" / (r["site_code"]+".html")
        accounted.add(p.resolve())
        checks.append(("form_source_manifest.csv", str(p.relative_to(ROOT)), "OK" if p.exists() and sha(p) == r["sha256"] else "MISSING_OR_HASH_MISMATCH"))
    extra_path = OUT / "legacy_unmanifested_source.csv"
    prior_extra = {r["local_path"]: r["sha256"] for r in read(extra_path)} if extra_path.exists() else {}
    extras = []
    for p in sorted((ROOT / "data/raw/air_quality/laqn/historical_laqn").rglob("*")):
        if p.is_file() and p.resolve() not in accounted:
            rel = str(p.relative_to(ROOT))
            digest = sha(p)
            extras.append({"local_path": rel, "bytes": p.stat().st_size, "sha256": digest,
                           "status": "LEGACY_UNMANIFESTED_EXCLUDED_FROM_COUNTS",
                           "note": "preserved pre-existing source; not used in accepted acquisition or processed counts"})
            checks.append(("legacy_unmanifested_source.csv", rel,
                           "OK" if not prior_extra or prior_extra.get(rel) == digest else "MISSING_OR_HASH_MISMATCH"))
    if extras:
        if not prior_extra:
            write(extra_path, extras)
    prior = (
        ("results/gate_l0/source_manifest.csv", lambda r: ROOT / r["path"]),
        ("results/gate_l0b/quality_csv_manifest.csv", lambda r: ROOT / "data/raw/l0b_quality" / f"{r['site_code']}_{r['year']}.csv"),
        ("results/gate_l0b/official_sources_manifest.csv", lambda r: ROOT / "data/raw/l0b_sources" / r["source_name"]),
        ("results/gate_l0c/additional_sources_manifest.csv", lambda r: ROOT / "data/raw/l0c_sources" / r["source_name"]),
    )
    for name, path_for in prior:
        for r in read(ROOT / name):
            p = path_for(r)
            checks.append((name, str(p.relative_to(ROOT)), "OK" if p.exists() and sha(p) == r["sha256"] else "MISSING_OR_HASH_MISMATCH"))
    raster = json.loads((HIST / "dem_spatial_metadata.json").read_text())
    p = ROOT / raster["raster_path"]
    checks.append(("dem_spatial_metadata.json", raster["raster_path"], "OK" if p.exists() and sha(p) == raster["sha256"] else "MISSING_OR_HASH_MISMATCH"))
    return checks


def verify_new():
    checks = []
    for name in ("laqn_weather_sample_manifest.csv", "laqn_weather_screen_manifest.csv",
                 "laqn_weather_core_manifest.csv", "laqn_weather_gapfill_manifest.csv", "open_meteo_era5_land_manifest.csv",
                 "air_quality_standardized_manifest.csv", "static_manifest.csv",
                 "laqn_weather_processed_manifest.csv", "open_meteo_era5_land_processed_manifest.csv",
                 "integrated_dataset_manifest.csv"):
        path = OUT / name
        if not path.exists():
            continue
        for r in read(path):
            if r.get("status", "SAVED") not in ("SAVED", "CACHED", "MIGRATED_VERIFIED", "ALREADY_MIGRATED"):
                continue
            rel = r.get("local_path", "")
            if not rel or not r.get("sha256"):
                continue
            p = ROOT / rel
            checks.append((name, rel, "OK" if p.exists() and sha(p) == r["sha256"] else "MISSING_OR_HASH_MISMATCH"))
    return checks


def verify():
    old = verify_historical()
    new = verify_new()
    result = {"verified_utc": datetime.now(timezone.utc).isoformat(),
              "historical_files_checked": len(old), "historical_status": dict(Counter(x[2] for x in old)),
              "d1d3_files_checked": len(new), "d1d3_status": dict(Counter(x[2] for x in new)),
              "problems": [{"manifest": a, "path": b, "status": c} for a,b,c in old+new if c != "OK"]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "source_hash_verification.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result, indent=2))
    if result["problems"]:
        raise RuntimeError("checksum verification failed")


def group_manifest(name, data_root, source, kind):
    path = OUT / name if (OUT / name).exists() else HIST / name
    if not path.exists():
        return None
    rows = read(path)
    saved = [r for r in rows if r.get("status", "SAVED") in ("SAVED", "CACHED") and r.get("local_path")]
    return {"kind": kind, "source": source, "physical_data_root": data_root,
            "file_manifest_path": str(path.relative_to(ROOT)), "file_manifest_sha256": sha(path),
            "files_manifested": len(saved), "bytes_manifested": sum(int(r.get("bytes") or 0) for r in saved),
            "status": "COMPLETE" if len(saved) == len(rows) else "PARTIAL",
            "note": "per-file paths and SHA-256 are in referenced manifest; old paths resolve via verified migration links"}


def manifests():
    raw_specs = (
        ("acquisition_manifest.csv", "data/raw/air_quality/laqn/historical_laqn", "LAQN 2016-2025 pollutant CSV"),
        ("partial_2026_manifest.csv", "data/raw/air_quality/laqn/historical_laqn", "LAQN partial 2026 pollutant CSV"),
        ("dem_source_manifest.csv", "data/raw/dem", "Copernicus DSM and GLA boundary"),
        ("laqn_weather_sample_manifest.csv", "data/raw/meteorology/observations/laqn/sample", "LAQN weather sample"),
        ("laqn_weather_screen_manifest.csv", "data/raw/meteorology/observations/laqn/screen", "LAQN weather screen"),
        ("laqn_weather_core_manifest.csv", "data/raw/meteorology/observations/laqn/core", "LAQN weather 2021-2024"),
        ("laqn_weather_gapfill_manifest.csv", "data/raw/meteorology/observations/laqn/gapfill", "LAQN weather quarter-year fallback"),
        ("open_meteo_era5_land_manifest.csv", "data/raw/meteorology/reanalysis/open_meteo_era5_land", "Open-Meteo ERA5-Land point extracts"),
    )
    processed_specs = (
        ("processed_parquet_manifest.csv", "data/processed/air_quality/hourly_pollutants", "LAQN original observed-only Parquet"),
        ("partial_2026_parquet_manifest.csv", "data/processed/air_quality/hourly_pollutants", "LAQN partial 2026 Parquet"),
        ("air_quality_standardized_manifest.csv", "data/processed/air_quality/standardized", "LAQN standardized numeric Parquet"),
        ("static_manifest.csv", "data/processed/static", "DSM station static Parquet"),
        ("laqn_weather_processed_manifest.csv", "data/processed/meteorology/observations/laqn", "LAQN weather Parquet"),
        ("open_meteo_era5_land_processed_manifest.csv", "data/processed/meteorology/reanalysis/open_meteo_era5_land", "ERA5-Land retrospective Parquet"),
        ("integrated_dataset_manifest.csv", "data/processed/integrated/retrospective_station_hour", "retrospective station-hour Parquet"),
    )
    raw = [group_manifest(*spec, "raw") for spec in raw_specs]
    proc = [group_manifest(*spec, "processed") for spec in processed_specs]
    forms = read(HIST / "form_source_manifest.csv")
    raw.append({"kind": "raw", "source": "LAQN historical site form HTML", "physical_data_root": "data/raw/air_quality/laqn/historical_laqn/forms",
                "file_manifest_path": "results/historical_acquisition/form_source_manifest.csv",
                "file_manifest_sha256": sha(HIST / "form_source_manifest.csv"), "files_manifested": len(forms),
                "bytes_manifested": sum(int(r["bytes"]) for r in forms), "status": "COMPLETE_HASH_VERIFIED",
                "note": "form HTML file names are site_code.html; per-file SHA-256 in referenced manifest"})
    extra_path = OUT / "legacy_unmanifested_source.csv"
    if extra_path.exists():
        extras = read(extra_path)
        raw.append({"kind": "raw", "source": "preserved legacy unmanifested LAQN sample; excluded from counts",
                    "physical_data_root": "data/raw/air_quality/laqn/historical_laqn",
                    "file_manifest_path": str(extra_path.relative_to(ROOT)), "file_manifest_sha256": sha(extra_path),
                    "files_manifested": len(extras), "bytes_manifested": sum(int(r["bytes"]) for r in extras),
                    "status": "PRESERVED_EXCLUDED", "note": "each local path and SHA-256 in referenced inventory"})
    migration = {r["original_relative_path"]: r for r in read(OUT / "migration_record.csv")}
    for legacy, label, manifest in (
        ("data/raw/laqn", "LAQN legacy API PM25 JSON", "results/gate_l0/source_manifest.csv"),
        ("data/raw/l0b_quality", "LAQN L0B PM25 quality CSV", "results/gate_l0b/quality_csv_manifest.csv"),
        ("data/raw/l0b_sources", "L0B official source documents", "results/gate_l0b/official_sources_manifest.csv"),
        ("data/raw/l0c_sources", "L0C official source documents", "results/gate_l0c/additional_sources_manifest.csv"),
    ):
        record = migration[legacy]
        raw.append({"kind": "raw", "source": label, "physical_data_root": record["physical_relative_path"],
                    "file_manifest_path": manifest, "file_manifest_sha256": sha(ROOT / manifest),
                    "files_manifested": record["file_count"], "bytes_manifested": record["bytes"],
                    "status": "COMPLETE_HASH_VERIFIED", "note": "physical tree SHA-256 in migration_record.csv; individual source hashes in referenced manifest"})
    write(OUT / "raw_data_manifest.csv", [r for r in raw if r])
    write(OUT / "processed_data_manifest.csv", [r for r in proc if r])
    print("dataset groups", len([r for r in raw if r]), "raw,", len([r for r in proc if r]), "processed")


def coverage():
    import math
    import pandas as pd
    # Reuse frozen, mask-only inventory rather than reparse 33 million values.
    src = read(ROOT / "results/l1a/pollutant_annual_coverage.csv")
    write(OUT / "pollutant_coverage.csv", [dict(r, audit_source="L1A pollutant_annual_coverage.csv; 2016-2025 original LAQN archive") for r in src])
    weather = []
    if (OUT / "laqn_weather_processed_manifest.csv").exists():
        for r in read(OUT / "laqn_weather_processed_manifest.csv"):
            frame = pd.read_parquet(ROOT / r["local_path"], columns=["source_site_code", "source_variable_code",
                "measurement_interval_start_utc", "qa_status_at_archive_retrieval"])
            for code, g in frame.groupby("source_variable_code"):
                weather.append({"source": "LAQN", "information_class": "RETROSPECTIVE_FINAL_ARCHIVE",
                    "year": int(g.measurement_interval_start_utc.dt.year.iloc[0]), "location_id": g.source_site_code.iloc[0],
                    "variable": code, "numeric_hours": len(g), "qa_R": int(g.qa_status_at_archive_retrieval.eq("R").sum()),
                    "qa_P": int(g.qa_status_at_archive_retrieval.eq("P").sum()),
                    "first_utc": str(g.measurement_interval_start_utc.min()), "last_utc": str(g.measurement_interval_start_utc.max()),
                    "source_manifest": "results/data_engineering/laqn_weather_processed_manifest.csv",
                    "filter_rule": "finite numeric hourly source weather only; present archive QA; retrospective; no filling"})
    if (OUT / "open_meteo_era5_land_processed_manifest.csv").exists():
        assignments = []
        for r in read(OUT / "open_meteo_era5_land_processed_manifest.csv"):
            fields = ("temperature_2m", "relative_humidity_2m", "dew_point_2m", "precipitation",
                      "surface_pressure", "wind_speed_10m", "wind_direction_10m", "wind_gusts_10m")
            frame = pd.read_parquet(ROOT / r["local_path"], columns=["coordinate_location_id", "utc_timestamp",
                "requested_latitude", "requested_longitude", "grid_latitude", "grid_longitude"]+list(fields))
            for key, g in frame.groupby("coordinate_location_id"):
                location = g.iloc[0]
                lat1, lon1, lat2, lon2 = map(math.radians, (location.requested_latitude,
                    location.requested_longitude, location.grid_latitude, location.grid_longitude))
                hav = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
                assignments.append({"coordinate_location_id": key, "requested_latitude": location.requested_latitude,
                    "requested_longitude": location.requested_longitude, "grid_latitude": location.grid_latitude,
                    "grid_longitude": location.grid_longitude, "great_circle_distance_km": 6371*2*math.asin(math.sqrt(hav)),
                    "source_processed_file": r["local_path"],
                    "filter_rule": "one distinct API nearest-grid assignment per saved 2021 coordinate; WGS84 haversine"})
                for field in fields:
                    weather.append({"source": "Open-Meteo ERA5-Land", "information_class": "RETROSPECTIVE_REANALYSIS",
                        "year": int(g.utc_timestamp.dt.year.iloc[0]), "location_id": key,
                        "variable": field, "numeric_hours": int(g[field].notna().sum()),
                        "qa_R": "", "qa_P": "", "first_utc": str(g.utc_timestamp.min()), "last_utc": str(g.utc_timestamp.max()),
                        "source_manifest": "results/data_engineering/open_meteo_era5_land_processed_manifest.csv",
                        "filter_rule": "nonnull value per requested API field; 2021 saved batches only; retrospective; no filling"})
        if assignments:
            write(OUT / "meteorology_grid_assignment.csv", assignments)
    if weather:
        write(OUT / "meteorology_coverage.csv", weather)
    if (OUT / "integrated_dataset_manifest.csv").exists():
        joined = []
        for r in read(OUT / "integrated_dataset_manifest.csv"):
            frame = pd.read_parquet(ROOT / r["local_path"], columns=["source_station_id", "PM25m_observed", "PM25m_qa",
                "laqn_WSPD_observed", "era5_land_wind_speed_10m_available",
                "era5_land_temperature_2m_available", "era5_land_relative_humidity_2m_available"])
            for site, g in frame.groupby("source_station_id"):
                joined.append({"year": r["year"], "source_station_id": site, "hours": len(g),
                    "pm25_observed": int(g.PM25m_observed.sum()), "pm25_R": int(g.PM25m_qa.eq("R").sum()),
                    "pm25_P": int(g.PM25m_qa.eq("P").sum()),
                    "laqn_wind_observed": int(g.laqn_WSPD_observed.sum()),
                    "era5_land_wind_available": int(g.era5_land_wind_speed_10m_available.sum()),
                    "era5_land_temperature_available": int(g.era5_land_temperature_2m_available.sum()),
                    "era5_land_relative_humidity_available": int(g.era5_land_relative_humidity_2m_available.sum()),
                    "data_source": r["local_path"],
                    "filter_rule": "hourly UTC station grid; observed masks only; no imputation; reanalysis retrospective"})
        write(OUT / "integrated_coverage.csv", joined)
    print("coverage rows", len(src), "pollutant", len(weather), "weather", len(joined) if 'joined' in locals() else 0, "integrated")


def joint():
    import pandas as pd
    manifest = read(OUT / "integrated_dataset_manifest.csv")
    primary = {r["site_code"] for r in read(ROOT / "results/gate_l0c/station_eligibility_l0c.csv")
               if r["tier_A_plus_B_ratified_coverage_pass"] == "YES"}
    if len(primary) != 25:
        raise ValueError(f"L0C primary network should contain 25 source site codes; got {len(primary)}")
    out = []
    pollutant_cols = ["PM25m", "PM10m", "NO2m", "NOm", "NOXm", "O3m", "SO2m", "COm", "FINE", "PM1m", "TSPm", "DUSTm"]
    combos = {
        "PM25m": ["PM25m"],
        "PM25m+PM10m": ["PM25m", "PM10m"],
        "PM25m+NO2m": ["PM25m", "NO2m"],
        "PM25m+PM10m+NO2m": ["PM25m", "PM10m", "NO2m"],
        "PM25m+SO2m": ["PM25m", "SO2m"],
        "PM25m+COm": ["PM25m", "COm"],
        "PM25m+all_12_source_species": pollutant_cols,
        "PM25m+LAQN_WSPD": ["PM25m", "laqn_WSPD"],
        "PM25m+LAQN_WSPD+WDIR+TMP": ["PM25m", "laqn_WSPD", "laqn_WDIR", "laqn_TMP"],
        "PM25m+ERA5_Land_temperature": ["PM25m", "era5_land_temperature_2m"],
        "PM25m+ERA5_Land_temperature+RH+dew": ["PM25m", "era5_land_temperature_2m", "era5_land_relative_humidity_2m", "era5_land_dew_point_2m"],
        "PM25m+ERA5_Land_wind_speed": ["PM25m", "era5_land_wind_speed_10m"],
    }
    cols = ["source_station_id"]+[x+"_observed" for x in pollutant_cols]+[x+"_qa" for x in pollutant_cols]+[
        "laqn_WSPD_observed", "laqn_WDIR_observed", "laqn_TMP_observed", "era5_land_wind_speed_10m_available",
        "era5_land_temperature_2m_available", "era5_land_relative_humidity_2m_available", "era5_land_dew_point_2m_available"]
    for row in manifest:
        frame = pd.read_parquet(ROOT / row["local_path"], columns=cols)
        for network, sub in (("all_158_source_codes", frame), ("L0C_primary_25", frame[frame.source_station_id.isin(primary)])):
            for name, members in combos.items():
                flags = [(sub[m+"_observed"] if m in pollutant_cols or m.startswith("laqn_") else sub[m+"_available"]) for m in members]
                observed = pd.concat(flags, axis=1).all(axis=1)
                ratified = sub.PM25m_qa.eq("R") & observed
                if all(m in pollutant_cols for m in members):
                    ratified &= pd.concat([sub[m+"_qa"].eq("R") for m in members], axis=1).all(axis=1)
                out.append({"year": row["year"], "network": network, "feature_combination": name,
                            "network_station_codes": sub.source_station_id.nunique(), "station_hours": len(sub),
                            "all_observed_station_hours": int(observed.sum()),
                            "all_ratified_pollutant_station_hours": int(ratified.sum()),
                            "pm25_observed_station_hours": int(sub.PM25m_observed.sum()),
                            "data_source": row["local_path"],
                            "filter_rule": "same-source-site UTC-hour masks; all-observed means no QA restriction; ratified means R for every pollutant; weather not ratification filtered; no complete-case station removal"})
    write(OUT / "joint_feature_availability.csv", out)
    print("joint combinations", len(out), "rows; L0C primary count", len(primary))


def integrity():
    import pandas as pd
    problems = []
    checks = []
    for row in read(OUT / "integrated_dataset_manifest.csv"):
        frame = pd.read_parquet(ROOT / row["local_path"])
        year = int(row["year"])
        keys = ["source_station_id", "utc_timestamp"]
        mismatch = {}
        mismatch["duplicate_keys"] = int(frame.duplicated(keys).sum())
        mismatch["non_utc_timestamps"] = int(str(frame.utc_timestamp.dt.tz) != "UTC")
        mismatch["wrong_year"] = int(frame.utc_timestamp.dt.year.ne(year).sum())
        mismatch["interval_end_mismatch"] = int(frame.measurement_interval_end_utc.ne(frame.utc_timestamp + pd.Timedelta(hours=1)).sum())
        for species in ("PM25m", "PM10m", "NO2m", "NOm", "NOXm", "O3m", "SO2m", "COm", "FINE", "PM1m", "TSPm", "DUSTm"):
            mismatch[species+"_mask_value_mismatch"] = int(frame[species+"_observed"].ne(frame[species+"_value"].notna()).sum())
        for code in ("WSPD", "WDIR", "TMP", "RHUM", "BP", "RAIN", "SOLR"):
            mismatch["laqn_"+code+"_mask_value_mismatch"] = int(frame["laqn_"+code+"_observed"].ne(frame["laqn_"+code+"_value"].notna()).sum())
        mismatch["era_wind_mask_value_mismatch"] = int(frame.era5_land_wind_speed_10m_available.ne(frame.era5_land_wind_speed_10m.notna()).sum())
        mismatch["pm25_manifest_count_difference"] = int(frame.PM25m_observed.sum()) - int(row["pm25_observed_rows"])
        mismatch["unknown_physical_ids_set"] = int(frame.physical_location_id.notna().sum())
        mismatch["publication_times_set"] = int(frame.first_publication_utc.notna().sum())
        checks.append({"year": year, "rows": len(frame), "station_codes": frame.source_station_id.nunique(),
                       "pm25_observed": int(frame.PM25m_observed.sum()),
                       "pm25_ratified": int(frame.PM25m_qa.eq("R").sum()),
                       "weather_wind_observed": int(frame.laqn_WSPD_observed.sum()),
                       "era_wind_available": int(frame.era5_land_wind_speed_10m_available.sum()),
                       "static_elevation_available": int(frame.surface_elevation_m_egm2008.notna().sum()),
                       "mismatch_counts": mismatch})
        problems.extend(f"{year}:{key}={value}" for key, value in mismatch.items() if value)
    report = {"checked_utc": datetime.now(timezone.utc).isoformat(), "source_rule": "entire integrated 2021-2024 station-hour view; values and masks only; no imputation", "years": checks, "problems": problems}
    (OUT / "integrated_integrity.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps({"years": len(checks), "rows": sum(x["rows"] for x in checks), "problems": problems}, indent=2))
    if problems:
        raise RuntimeError("integrated integrity failure")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=("verify", "manifests", "coverage", "joint", "integrity"))
    args = p.parse_args()
    {"verify": verify, "manifests": manifests, "coverage": coverage, "joint": joint,
     "integrity": integrity}[args.command]()
