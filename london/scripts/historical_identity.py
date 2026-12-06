#!/usr/bin/env python3
"""Flag co-located LAQN source codes without merging or choosing canonical sites."""
import csv
from datetime import date
from pathlib import Path

from pyproj import Geod

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/historical_acquisition"


def d(value, default):
    return date.fromisoformat(value[:10]) if value else default


def run():
    with (OUT / "station_species_form_inventory.csv").open(newline="") as f:
        sites = {r["site_code"]: r for r in csv.DictReader(f)}
    geod = Geod(ellps="WGS84")
    rows = []
    values = sorted(sites.values(), key=lambda r: r["site_code"])
    for i, a in enumerate(values):
        for b in values[i+1:]:
            lon1, lat1, lon2, lat2 = map(float, (a["longitude"], a["latitude"], b["longitude"], b["latitude"]))
            _, _, distance = geod.inv(lon1, lat1, lon2, lat2)
            if distance > 100:
                continue
            first = max(date(2016, 1, 1), d(a["site_opened"], date(1900, 1, 1)), d(b["site_opened"], date(1900, 1, 1)))
            last = min(date(2025, 12, 31), d(a["site_closed"], date(2100, 1, 1)), d(b["site_closed"], date(2100, 1, 1)))
            rows.append({"site_code_a": a["site_code"], "site_code_b": b["site_code"],
                         "site_name_a": a["site_name"], "site_name_b": b["site_name"],
                         "distance_m_wgs84": round(distance, 2), "identical_reported_coordinates": distance == 0,
                         "metadata_operating_intervals_overlap_2016_2025": first <= last,
                         "site_type_a": a["site_type"], "site_type_b": b["site_type"],
                         "data_source": "station_species_form_inventory.csv → LAQN site forms and official site metadata",
                         "filter_rule": "source site-code pairs <=100 m WGS84 geodesic; descriptive co-location review only; no measurement merge"})
    path = OUT / "station_identity_candidates.csv"
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("co-location pairs <=100m", len(rows), "identical", sum(r["identical_reported_coordinates"] for r in rows))


if __name__ == "__main__":
    run()
