#!/usr/bin/env python3
"""Build source-labelled retrospective station-hour tables; no model tensors/splits."""
import csv
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / "results/data_engineering"
AQ = ROOT / "data/processed/air_quality/standardized/source=laqn"
LAQN_WX = ROOT / "data/processed/meteorology/observations/laqn"
ERA5 = ROOT / "data/processed/meteorology/reanalysis/open_meteo_era5_land"
DEST = ROOT / "data/processed/integrated/retrospective_station_hour"
VIEW = ROOT / "data/processed/candidate_datasets/London-Retrospective/manifest.json"
SPECIES = ("PM25m", "PM10m", "NO2m", "NOm", "NOXm", "O3m", "SO2m", "COm", "FINE", "PM1m", "TSPm", "DUSTm")
WX = ("WSPD", "WDIR", "TMP", "RHUM", "BP", "RAIN", "SOLR")
ERA_FIELDS = ("temperature_2m", "relative_humidity_2m", "dew_point_2m", "precipitation",
              "surface_pressure", "wind_speed_10m", "wind_direction_10m", "wind_gusts_10m")


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024*1024), b""):
            h.update(b)
    return h.hexdigest()


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def load_parts(directory, columns):
    import pandas as pd
    parts = sorted(directory.rglob("*.parquet")) if directory.exists() else []
    if not parts:
        return pd.DataFrame(columns=columns)
    return pd.concat((pd.read_parquet(p, columns=columns) for p in parts), ignore_index=True)


def aligned_columns(base, source, site_col, time_col, prefix, value_col, qa_col, unit_col):
    import pandas as pd
    if source.empty:
        base[prefix+"_value"] = float("nan")
        base[prefix+"_observed"] = False
        base[prefix+"_qa"] = None
        base[prefix+"_unit"] = None
        return
    keys = source[[site_col, time_col]].rename(columns={site_col: "source_station_id", time_col: "utc_timestamp"})
    if keys.duplicated().any():
        raise ValueError("duplicate source station/hour for " + prefix)
    source = source.rename(columns={site_col: "source_station_id", time_col: "utc_timestamp"}).set_index(["source_station_id", "utc_timestamp"])
    aligned = source.reindex(base.index)
    base[prefix+"_value"] = pd.to_numeric(aligned[value_col], errors="coerce").to_numpy()
    base[prefix+"_observed"] = aligned[value_col].notna().to_numpy()
    base[prefix+"_qa"] = aligned[qa_col].to_numpy()
    base[prefix+"_unit"] = aligned[unit_col].to_numpy()


def build_year(year, identities, elevations):
    import pandas as pd
    codes = sorted(identities)
    hours = pd.date_range(f"{year}-01-01", f"{year+1}-01-01", freq="h", inclusive="left", tz="UTC")
    index = pd.MultiIndex.from_product([codes, hours], names=["source_station_id", "utc_timestamp"])
    base = pd.DataFrame(index=index)
    base["measurement_interval_end_utc"] = index.get_level_values(1) + pd.Timedelta(hours=1)
    for species in SPECIES:
        directory = AQ / f"species={species}" / f"year={year}"
        part = load_parts(directory, ["source_station_id", "measurement_interval_start_utc", "measurement_value",
                                      "qa_status_at_archive_retrieval", "original_unit"])
        aligned_columns(base, part, "source_station_id", "measurement_interval_start_utc", species,
                        "measurement_value", "qa_status_at_archive_retrieval", "original_unit")
    directory = LAQN_WX / f"year={year}"
    weather_cols = ["source_site_code", "source_variable_code", "measurement_interval_start_utc",
                    "measurement_value", "qa_status_at_archive_retrieval", "original_unit"]
    weather = load_parts(directory, weather_cols)
    for code in WX:
        part = weather[weather.source_variable_code.eq(code)] if not weather.empty else weather
        aligned_columns(base, part, "source_site_code", "measurement_interval_start_utc", "laqn_"+code,
                        "measurement_value", "qa_status_at_archive_retrieval", "original_unit")
    base = base.reset_index()
    base["provisional_coordinate_location_id"] = base.source_station_id.map(lambda s: identities[s]["provisional_coordinate_location_id"])
    base["physical_location_id"] = None
    base["latitude_wgs84"] = base.source_station_id.map(lambda s: float(identities[s]["latitude"]))
    base["longitude_wgs84"] = base.source_station_id.map(lambda s: float(identities[s]["longitude"]))
    base["site_type"] = base.source_station_id.map(lambda s: identities[s]["site_type"])
    base["instrument_evidence_tier"] = base.source_station_id.map(lambda s: identities[s]["measurement_tier"])
    base["surface_elevation_m_egm2008"] = base.source_station_id.map(lambda s: elevations.get(s))
    base["static_source"] = "Copernicus GLO-30 Public 2021 DSM"
    base["information_class"] = "RETROSPECTIVE_VALID_TIME_ALIGNED"
    base["first_publication_utc"] = pd.NaT
    era = load_parts(ERA5 / f"year={year}", ["coordinate_location_id", "utc_timestamp", "grid_latitude", "grid_longitude"]+list(ERA_FIELDS))
    if not era.empty:
        if era.duplicated(["coordinate_location_id", "utc_timestamp"]).any():
            raise ValueError("duplicate reanalysis coordinate/hour")
        era = era.rename(columns={"coordinate_location_id": "provisional_coordinate_location_id"})
        era = era.rename(columns={x: "era5_land_"+x for x in ERA_FIELDS})
        era = era.rename(columns={"grid_latitude": "era5_land_grid_latitude", "grid_longitude": "era5_land_grid_longitude"})
        base = base.merge(era, on=["provisional_coordinate_location_id", "utc_timestamp"], how="left", validate="many_to_one")
    else:
        for field in ERA_FIELDS:
            base["era5_land_"+field] = float("nan")
        base["era5_land_grid_latitude"] = float("nan")
        base["era5_land_grid_longitude"] = float("nan")
    for field in ERA_FIELDS:
        base["era5_land_"+field+"_available"] = base["era5_land_"+field].notna()
    base["era5_land_source"] = "Open-Meteo API model=era5_land; RETROSPECTIVE_REANALYSIS"
    if len(base) != len(index) or base.duplicated(["source_station_id", "utc_timestamp"]).any():
        raise ValueError("integrated site-hour key mismatch")
    dest = DEST / f"year={year}" / f"london_retrospective_{year}.parquet"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        tmp = dest.with_name(dest.name+".part")
        base.to_parquet(tmp, index=False, compression="zstd")
        os.link(tmp, dest); tmp.unlink()
    return {"year": year, "local_path": str(dest.relative_to(ROOT)), "rows": len(base),
            "stations": len(codes), "pm25_observed_rows": int(base.PM25m_observed.sum()),
            "pm25_ratified_rows": int((base.PM25m_qa == "R").sum()),
            "laqn_wind_speed_rows": int(base.laqn_WSPD_observed.sum()),
            "era5_land_wind_speed_rows": int(base.era5_land_wind_speed_10m_available.sum()),
            "bytes": dest.stat().st_size, "sha256": sha(dest),
            "filter_rule": "all 158 catalogued site codes x each UTC hour; 12 LAQN species; available LAQN weather; partial Open-Meteo ERA5-Land; no imputation; retrospective only"}


def run():
    import pandas as pd
    identities = {r["source_site_code"]: r for r in read_csv(ROOT / "results/l1a/station_identity_register.csv")}
    static = pd.read_parquet(ROOT / "data/processed/static/station_dsm_elevation.parquet")
    elevations = dict(zip(static.site_code, static.surface_elevation_m_egm2008))
    rows = []
    for year in (2021, 2022, 2023, 2024):
        rows.append(build_year(year, identities, elevations))
        print("integrated", year, rows[-1]["rows"], "hours", rows[-1]["bytes"], "bytes", flush=True)
    manifest = RESULT / "integrated_dataset_manifest.csv"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    with manifest.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    VIEW.parent.mkdir(parents=True, exist_ok=True)
    sources = [RESULT / x for x in ("air_quality_standardized_manifest.csv", "laqn_weather_core_manifest.csv",
                                    "laqn_weather_gapfill_manifest.csv", "laqn_weather_processed_manifest.csv",
                                    "open_meteo_era5_land_processed_manifest.csv", "static_manifest.csv")]
    version = {"dataset_id": "London-Retrospective-D1D3-v1", "status": "PARTIAL_WEATHER_COVERAGE; NOT_MODEL_READY",
               "information_policy": "RETROSPECTIVE_VALID_TIME_ALIGNED; no operational issue-time claim",
               "feature_registry_version": "L1C candidate; 12 source pollutant codes retained",
               "station_identity_policy": "source site code; physical ID unknown; coordinate key provisional",
               "observation_quality_policy": "R/P preserved separately; negatives retained; no target eligibility selection",
               "unit_policy": "source returned units retained; no harmonization",
               "created_utc": datetime.now(timezone.utc).isoformat(),
               "processing_code_base_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip(),
               "processing_script_sha256": sha(Path(__file__)),
               "source_manifest_sha256": {str(p.relative_to(ROOT)): sha(p) for p in sources if p.exists()},
               "partitions": rows}
    VIEW.write_text(json.dumps(version, indent=2)+"\n")
    print("view", VIEW.relative_to(ROOT))


if __name__ == "__main__":
    run()
