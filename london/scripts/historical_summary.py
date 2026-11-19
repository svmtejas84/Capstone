#!/usr/bin/env python3
"""Write a machine-readable, outcome-free acquisition summary from audited tables."""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/historical_acquisition"


def run():
    manifest = pd.read_csv(OUT / "acquisition_manifest.csv", keep_default_na=False)
    if not manifest.status.eq("SAVED").all():
        raise RuntimeError("2016–2025 acquisition manifest incomplete")
    station = pd.read_csv(OUT / "station_year_coverage.csv", keep_default_na=False)
    pollutant = pd.read_csv(OUT / "pollutant_year_coverage.csv", keep_default_na=False)
    joint = pd.read_csv(OUT / "joint_feature_availability.csv", keep_default_na=False)
    form = pd.read_csv(OUT / "station_species_form_inventory.csv", keep_default_na=False)
    partial_manifest = pd.read_csv(OUT / "partial_2026_manifest.csv", keep_default_na=False)
    partial = pd.read_csv(OUT / "partial_2026_coverage.csv", keep_default_na=False) if (OUT / "partial_2026_coverage.csv").exists() else None
    dem = pd.read_csv(OUT / "dem_station_elevations.csv", keep_default_na=False)
    active = station[station.observed_rows > 0]
    pm = pollutant[pollutant.source_species_code.eq("PM25m")]
    annual_pm = [{"year": int(r.year), "source_site_codes_with_observations": int(r.stations_with_observations),
                  "distinct_exact_coordinate_points": int(r.distinct_exact_coordinate_points_with_observations),
                  "observed_hours": int(r.observed_rows), "ratified_hours": int(r.ratified_observed_rows),
                  "provisional_hours": int(r.provisional_observed_rows)} for r in pm.itertuples()]
    jt = joint.groupby(["quality_policy", "feature_combination"], as_index=False)[["joint_observed_hours", "hours_in_year"]].sum()
    jt["fraction_of_pm25_observed_site_hours"] = jt.apply(
        lambda r: r["joint_observed_hours"] / jt[(jt.quality_policy == r["quality_policy"]) &
                                                        (jt.feature_combination == "PM2.5")].iloc[0].joint_observed_hours
        if jt[(jt.quality_policy == r["quality_policy"]) & (jt.feature_combination == "PM2.5")].iloc[0].joint_observed_hours else None,
        axis=1)
    result = {
        "source_commit": "a9da65e8cbc0accf2a721eebe794ef06cc6342f5",
        "ten_year_window_utc": "[2016-01-01T00:00:00Z, 2026-01-01T00:00:00Z)",
        "ten_year_requests_saved": int(len(manifest)),
        "ten_year_source_bytes": int(manifest.bytes.sum()),
        "site_codes_with_form": int(form.site_code.nunique()),
        "site_codes_with_numeric_pollutant_observations": int(active.site_code.nunique()),
        "exact_coordinate_points_in_form": int(form[["site_code", "latitude", "longitude"]].drop_duplicates("site_code")[["latitude", "longitude"]].drop_duplicates().shape[0]),
        "source_species_codes_in_form": sorted(form.source_species_code.unique().tolist()),
        "source_species_codes_with_numeric_observations": sorted(active.source_species_code.unique().tolist()),
        "ten_year_observed_pollutant_rows": int(station.observed_rows.sum()),
        "ten_year_ratified_pollutant_rows": int(station.ratified_observed_rows.sum()),
        "ten_year_provisional_pollutant_rows": int(station.provisional_observed_rows.sum()),
        "ten_year_unknown_qa_pollutant_rows": int(station.unknown_quality_observed_rows.sum()),
        "ten_year_negative_pollutant_rows": int(station.negative_observed_rows.sum()),
        "annual_pm25": annual_pm,
        "joint_feature_source_station_hours": jt.to_dict("records"),
        "dem_stations_sampled": int(dem.sample_status.eq("SAMPLED").sum()),
        "dem_stations_in_metadata": int(len(dem)),
        "partial_2026_requests_saved": int(partial_manifest.status.eq("SAVED").sum()),
        "partial_2026_requests_planned": int(len(partial_manifest)),
        "partial_2026_observed_rows": int(partial.observed_rows.sum()) if partial is not None else None,
    }
    (OUT / "acquisition_summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    run()
