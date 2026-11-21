#!/usr/bin/env python3
"""L1C read-only time/wind checks and mask-only density diagnostics.

No pollutant concentrations, model outputs, or final split/holdout files are read.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from math import atan2, cos, radians, sin, sqrt, degrees
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UTC = timezone.utc


def require_utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise ValueError("Timestamp must be explicitly UTC")
    return value


def laqn_hour_end(label_start_utc: datetime) -> datetime:
    """Official LAQN hourly DateTime labels the beginning of [start, end)."""
    return require_utc(label_start_utc) + timedelta(hours=1)


def permissible_observation(label_start_utc: datetime, first_published_utc: datetime | None,
                            forecast_origin_utc: datetime) -> bool:
    """Unknown publication time is never strict-primary permission."""
    require_utc(forecast_origin_utc)
    if first_published_utc is None:
        return False
    return laqn_hour_end(label_start_utc) <= require_utc(first_published_utc) <= forecast_origin_utc


def permissible_forecast(issued_utc: datetime, published_utc: datetime | None,
                         forecast_origin_utc: datetime) -> bool:
    require_utc(issued_utc)
    require_utc(forecast_origin_utc)
    return published_utc is not None and issued_utc <= require_utc(published_utc) <= forecast_origin_utc


def wind_bearings_from_uv(u_east: float, v_north: float) -> tuple[float | None, float | None]:
    """Return meteorological FROM and transport TO clockwise-from-north degrees."""
    if u_east == 0 and v_north == 0:
        return None, None
    to = degrees(atan2(u_east, v_north)) % 360.0
    return (to + 180.0) % 360.0, to


def initial_bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """True-north great-circle bearing, independent of projected-grid convergence."""
    p1, p2, dl = radians(lat1), radians(lat2), radians(lon2-lon1)
    return degrees(atan2(sin(dl)*cos(p2), cos(p1)*sin(p2)-sin(p1)*cos(p2)*cos(dl))) % 360.0


def corrected_cone_active(edge_bearing_deg: float, wind_from_deg: float | None,
                          half_angle_deg: float = 37.5) -> bool:
    if wind_from_deg is None:
        return False
    transport_to = (wind_from_deg + 180.0) % 360.0
    delta = (edge_bearing_deg - transport_to + 180.0) % 360.0 - 180.0
    return abs(delta) <= half_angle_deg


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    a = sin(radians(lat2-lat1)/2)**2 + cos(radians(lat1))*cos(radians(lat2))*sin(radians(lon2-lon1)/2)**2
    return 2*6371.0088*atan2(sqrt(a), sqrt(max(0, 1-a)))


def mask_diagnostics():
    """Print illustrative coordinate-only nested subset availability; choose no test sites."""
    import pandas as pd
    import numpy as np
    import pyarrow.dataset as ds

    inv = pd.read_csv(ROOT / "results/l1a/pm25_network_inventory.csv", dtype=str, keep_default_na=False)
    inv = inv[inv.ratified_17520_screen_2022_2025.eq("YES") & inv.tier.isin(["A", "B"])].copy()
    assert len(inv) == 25
    inv["lat"] = inv.latitude.astype(float)
    inv["lon"] = inv.longitude.astype(float)
    assert inv.coordinate_location_id.nunique() == 25
    # A stable coordinate-only farthest-first ordering. This is a diagnostic,
    # neither a chosen training subset nor a geographic evaluation set.
    points = {r.site_code: (r.lat, r.lon) for r in inv.itertuples()}
    remaining = set(points)
    order = [min(remaining)]
    remaining.remove(order[0])
    while remaining:
        chosen = max(sorted(remaining), key=lambda c: min(haversine_km(*points[c], *points[s]) for s in order))
        order.append(chosen)
        remaining.remove(chosen)
    directory = ROOT / "data/processed/hourly_pollutants/source=laqn/species=PM25m"
    dataset = ds.dataset(str(directory), format="parquet", partitioning="hive")
    filt = ds.field("year").isin([2021, 2022, 2023, 2024, 2025]) & ds.field("source_station_id").isin(order)
    frame = dataset.to_table(columns=["source_station_id", "utc_timestamp", "qa_status"], filter=filt).to_pandas()
    frame = frame.loc[frame.qa_status.eq("R"), ["source_station_id", "utc_timestamp"]].drop_duplicates()
    frame["utc_timestamp"] = pd.to_datetime(frame.utc_timestamp, utc=True)
    for year in (2022, 2023, 2024, 2025):
        timeline = pd.date_range(f"{year}-01-01", f"{year+1}-01-01", freq="h", inclusive="left", tz="UTC")
        for size in (5, 10, 15, 20):
            subset = set(order[:size])
            counts = frame[frame.source_station_id.isin(subset) & frame.utc_timestamp.dt.year.eq(year)].groupby("utc_timestamp").source_station_id.nunique().reindex(timeline, fill_value=0)
            print(f"{year},{size},{counts.mean():.3f},{counts.median():.0f},{(counts>=size*.8).mean()*100:.2f}")
    print("illustrative_order=" + ",".join(order))
    print("source=observed-only PM25m Parquet; qa=R; coordinates=pm25_network_inventory.csv; no concentration values read")


if __name__ == "__main__":
    mask_diagnostics()
