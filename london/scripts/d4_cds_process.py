#!/usr/bin/env python3
"""Decode validated CDS ERA5 GRIB to station-hour retrospective weather.

Native ecCodes units are authoritative. No operational availability is implied.
"""
import csv
import hashlib
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from d4_weather_math import relative_humidity_from_kelvin

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "results/d4_meteorology/cds_era5_request_plan.csv"
ANNUAL_PLAN = ROOT / "results/d4_meteorology/cds_era5_annual_request_plan.csv"
STATIONS = ROOT / "results/l1a/station_identity_register.csv"
RAW = ROOT / "data/raw/meteorology/reanalysis/cds_era5_single_levels"
WEATHER = ROOT / "data/processed/meteorology/reanalysis/cds_era5_single_levels"
INTEGRATED = ROOT / "data/processed/integrated/retrospective_station_hour_d4"
OLD = ROOT / "data/processed/integrated/retrospective_station_hour"
FIELDS = {"10u": "u10_m_s", "10v": "v10_m_s", "2t": "temperature_2m_k",
          "2d": "dewpoint_2m_k", "sp": "surface_pressure_pa", "tp": "precipitation_1h_m"}
UNITS = {"10u": "m s**-1", "10v": "m s**-1", "2t": "K", "2d": "K", "sp": "Pa", "tp": "m"}
RANGES = {"10u":(-100,100),"10v":(-100,100),"2t":(180,330),"2d":(180,330),
          "sp":(70000,110000),"tp":(-0.000001,1)}


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def station_coordinates():
    with STATIONS.open(newline="") as f:
        rows = list(csv.DictReader(f))
    return [(r["source_site_code"], float(r["latitude"]), float(r["longitude"])) for r in rows]


def bilinear_mapping(grid_lat, grid_lon, stations):
    """Return four source-cell indices and weights per station, with no extrapolation."""
    lat_unique = np.unique(grid_lat)
    lon_unique = np.unique(grid_lon)
    positions = {(round(float(a), 8), round(float(o), 8)): i for i, (a, o) in enumerate(zip(grid_lat, grid_lon))}
    indices, weights = [], []
    for _, lat, lon in stations:
        if not (lat_unique[0] <= lat <= lat_unique[-1] and lon_unique[0] <= lon <= lon_unique[-1]):
            raise ValueError(f"station outside ERA5 grid centres: {lat}, {lon}")
        j = min(max(int(np.searchsorted(lat_unique, lat)), 1), len(lat_unique)-1)
        i = min(max(int(np.searchsorted(lon_unique, lon)), 1), len(lon_unique)-1)
        y0,y1 = lat_unique[j-1:j+1]; x0,x1 = lon_unique[i-1:i+1]
        fy = (lat-y0)/(y1-y0); fx = (lon-x0)/(x1-x0)
        pts = [(y0,x0),(y0,x1),(y1,x0),(y1,x1)]
        indices.append([positions[(round(float(y),8),round(float(x),8))] for y,x in pts])
        weights.append([(1-fy)*(1-fx),(1-fy)*fx,fy*(1-fx),fy*fx])
    return np.asarray(indices), np.asarray(weights)


def decode_grib(path, expected_year, expected_month=None, sample_day=None, months=None):
    """Decode one source. `months` (iterable of ints) allows a multi-month block of one year."""
    months=tuple(sorted(months)) if months else None
    import eccodes
    stations = station_coordinates()
    mapping = None
    records = {}
    with path.open("rb") as handle:
        while True:
            gid = eccodes.codes_grib_new_from_file(handle)
            if gid is None:
                break
            try:
                field = eccodes.codes_get(gid, "shortName")
                unit = eccodes.codes_get(gid, "units")
                if field not in FIELDS or unit != UNITS[field]:
                    raise ValueError(f"unexpected source field/unit {field}/{unit}")
                valid = datetime.strptime(str(eccodes.codes_get(gid,"validityDate")) +
                    f"{eccodes.codes_get(gid,'validityTime'):04d}", "%Y%m%d%H%M").replace(tzinfo=timezone.utc)
                if valid.year != expected_year or (expected_month is not None and valid.month!=expected_month) or (
                        months is not None and valid.month not in months):
                    raise ValueError(f"out-of-partition valid time {valid}")
                if int(eccodes.codes_get(gid,"numberOfMissing")):
                    raise ValueError("source GRIB has missing cells")
                values = np.asarray(eccodes.codes_get_values(gid))
                low,high=RANGES[field]
                if not np.isfinite(values).all() or values.min()<low or values.max()>high:
                    raise ValueError(f"source field outside expected physical range: {field} {valid}")
                if mapping is None:
                    lat = np.asarray(eccodes.codes_get_array(gid,"latitudes"))
                    lon = np.asarray(eccodes.codes_get_array(gid,"longitudes"))
                    mapping = bilinear_mapping(lat,lon,stations)
                    grid_size=len(lat)
                elif len(values)!=grid_size:
                    raise ValueError("source GRIB grid size changed")
                idx,w = mapping
                sampled = (values[idx]*w).sum(axis=1)
                key=(valid,field)
                if key in records:
                    raise ValueError(f"duplicate source field/time {key}")
                records[key]=sampled
            finally:
                eccodes.codes_release(gid)
    start=(f"{expected_year}-{expected_month:02d}-{sample_day:02d}" if sample_day else
           (f"{expected_year}-{expected_month:02d}-01" if expected_month else f"{expected_year}-01-01"))
    periods=(24 if sample_day else (pd.Period(f"{expected_year}-{expected_month:02d}").days_in_month*24
                              if expected_month else (8784 if expected_year%4==0 else 8760)))
    hours=pd.date_range(start,periods=periods,freq="h",tz="UTC")
    if months is not None:
        hours=pd.DatetimeIndex(np.concatenate([pd.date_range(f"{expected_year}-{m:02d}-01",
            periods=pd.Period(f"{expected_year}-{m:02d}").days_in_month*24,freq="h",tz="UTC").values for m in months])).tz_localize("UTC")
    if set(records) != {(t.to_pydatetime(),f) for t in hours for f in FIELDS}:
        raise ValueError("incomplete GRIB field/hour matrix")
    n=len(stations)
    data={"source_station_id":np.repeat([s[0] for s in stations],len(hours)),
          "utc_timestamp":np.tile(hours,n)}
    for field,name in FIELDS.items():
        matrix=np.stack([records[(t.to_pydatetime(),field)] for t in hours])
        data["cds_era5_"+name]=matrix.T.ravel()
    frame=pd.DataFrame(data)
    u=frame["cds_era5_u10_m_s"].to_numpy(); v=frame["cds_era5_v10_m_s"].to_numpy()
    speed=np.hypot(u,v)
    direction=(np.degrees(np.arctan2(-u,-v))+360)%360
    direction[speed==0]=np.nan
    frame["cds_era5_wind_speed_m_s"]=speed
    frame["cds_era5_wind_from_degrees"]=direction
    frame["cds_era5_relative_humidity_pct"]=[relative_humidity_from_kelvin(t,d) for t,d in zip(frame["cds_era5_temperature_2m_k"],frame["cds_era5_dewpoint_2m_k"])]
    frame["cds_era5_precipitation_1h_mm"]=frame["cds_era5_precipitation_1h_m"]*1000
    frame["cds_era5_available"]=True
    frame["cds_era5_source_valid_utc"]=frame["utc_timestamp"]
    frame["cds_era5_operational_issue_utc"]=pd.NaT
    frame["cds_era5_source"]="CDS ERA5 hourly single levels; retrospective reanalysis"
    frame["cds_era5_spatial_mapping"]="bilinear on native 0.25-degree grid"
    frame["cds_era5_precipitation_interval_start_utc"]=frame["utc_timestamp"]-pd.Timedelta(hours=1)
    return frame


def write_parquet_immutable(frame,path):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        return sha(path)
    tmp=path.with_suffix(path.suffix+".part")
    if tmp.exists():
        raise RuntimeError(f"partial output exists: {tmp}")
    pq.write_table(pa.Table.from_pandas(frame,preserve_index=False),tmp,compression="zstd")
    os.link(tmp,path);tmp.unlink()
    return sha(path)


def read_native_parquet(path):
    """Read exactly the file schema, without Hive columns inferred from folders."""
    return pq.ParquetFile(path).read().to_pandas()


def process_month(year,month):
    with PLAN.open(newline="") as f:
        rows=list(csv.DictReader(f))
    id=f"era5_{year}{month:02d}"
    row=next(r for r in rows if r["request_id"]==id)
    if row["status"] not in ("SAVED","CACHED"):
        raise RuntimeError(f"source partition not downloaded: {id}")
    raw=ROOT/row["target_path"]
    if sha(raw)!=row["sha256"]:
        raise ValueError(f"source hash mismatch: {id}")
    frame=decode_grib(raw,year,month)
    target=WEATHER/f"year={year}"/f"month={month:02d}"/f"era5_station_hour_{year}{month:02d}.parquet"
    digest=write_parquet_immutable(frame,target)
    print("PROCESSED",id,len(frame),target.relative_to(ROOT),digest,flush=True)


def process_annual(year):
    with ANNUAL_PLAN.open(newline="") as f:
        rows=list(csv.DictReader(f))
    row=next(r for r in rows if r["request_id"]==f"era5_{year}_annual")
    if row["status"] not in ("SAVED","CACHED"):
        raise RuntimeError(f"annual source not saved: {year}")
    source=ROOT/row["target_path"]
    if sha(source)!=row["sha256"]:
        raise ValueError(f"annual source hash mismatch: {year}")
    frame=decode_grib(source,year)
    for month in range(1,13):
        part=frame[frame.utc_timestamp.dt.month==month]
        target=WEATHER/f"year={year}"/f"month={month:02d}"/f"era5_station_hour_{year}{month:02d}.parquet"
        if target.exists():
            # Month already processed from a monthly source: never overwrite it,
            # but refuse to continue if the annual source disagrees.
            existing=read_native_parquet(target)
            try:
                pd.testing.assert_frame_equal(part.reset_index(drop=True),existing.reset_index(drop=True),
                                              check_dtype=False)
            except AssertionError as exc:
                raise ValueError(f"annual and monthly sources disagree for {year}-{month:02d}") from exc
        digest=write_parquet_immutable(part,target)
        print("PROCESSED",year,month,len(part),target.relative_to(ROOT),digest,flush=True)


def integrate_year(year):
    paths=[WEATHER/f"year={year}"/f"month={m:02d}"/f"era5_station_hour_{year}{m:02d}.parquet" for m in range(1,13)]
    if any(not p.exists() for p in paths):
        raise RuntimeError(f"year {year} has missing processed months")
    weather=pd.concat((read_native_parquet(p) for p in paths),ignore_index=True)
    old=OLD/f"year={year}"/f"london_retrospective_{year}.parquet"
    base=read_native_parquet(old)
    keys=["source_station_id","utc_timestamp"]
    if weather.duplicated(keys).any() or base.duplicated(keys).any():
        raise ValueError("duplicate station-hour key")
    merged=base.merge(weather,on=keys,how="left",validate="one_to_one",sort=False)
    if len(merged)!=len(base) or merged["cds_era5_available"].isna().any():
        raise ValueError("ERA5 coverage or base row count incomplete")
    # Base pollutant values and QA are copied byte-for-byte at table level.
    for column in base.columns:
        if not merged[column].equals(base[column]):
            raise ValueError(f"source column changed: {column}")
    target=INTEGRATED/f"year={year}"/f"london_retrospective_d4_{year}.parquet"
    digest=write_parquet_immutable(merged,target)
    print("INTEGRATED",year,len(merged),target.relative_to(ROOT),digest,flush=True)


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["month","annual","year"])
    p.add_argument("year",type=int)
    p.add_argument("month",type=int,nargs="?")
    a=p.parse_args()
    if a.mode=="month":
        if a.month is None: p.error("month required")
        process_month(a.year,a.month)
    elif a.mode=="annual":process_annual(a.year)
    else: integrate_year(a.year)
