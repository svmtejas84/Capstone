#!/usr/bin/env python3
"""Audit retained 25-code weather masks; never reads concentration values."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/d4_meteorology/existing_25_station_weather_coverage.csv"
BASE = ROOT / "data/processed/integrated/retrospective_station_hour"
FIELDS = (
    ("LAQN", "wind_speed", "laqn_WSPD_observed"),
    ("LAQN", "wind_direction", "laqn_WDIR_observed"),
    ("LAQN", "wind_speed_and_direction", ("laqn_WSPD_observed", "laqn_WDIR_observed")),
    ("LAQN", "temperature", "laqn_TMP_observed"),
    ("LAQN", "relative_humidity", "laqn_RHUM_observed"),
    ("LAQN", "surface_pressure", "laqn_BP_observed"),
    ("LAQN", "precipitation", "laqn_RAIN_observed"),
    ("Open-Meteo ERA5-Land", "temperature", "era5_land_temperature_2m_available"),
    ("Open-Meteo ERA5-Land", "relative_humidity", "era5_land_relative_humidity_2m_available"),
    ("Open-Meteo ERA5-Land", "dew_point", "era5_land_dew_point_2m_available"),
    ("Open-Meteo ERA5-Land", "wind_speed", "era5_land_wind_speed_10m_available"),
    ("CDS ERA5", "wind_speed", None),
)


def primary_codes():
    with (ROOT / "results/gate_l0c/station_eligibility_l0c.csv").open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    sites = {row["site_code"] for row in rows if row["tier_A_plus_B_ratified_coverage_pass"] == "YES"}
    if len(sites) != 25:
        raise ValueError("L0C 25-code reference changed")
    return sites


def longest_false_run(flags):
    longest = current = 0
    for observed in flags:
        current = 0 if observed else current + 1
        longest = max(longest, current)
    return longest


def run():
    import pandas as pd
    sites = primary_codes()
    output = []
    for year in range(2021, 2025):
        path = BASE / f"year={year}" / f"london_retrospective_{year}.parquet"
        cols = ["source_station_id", "utc_timestamp", "PM25m_observed", "PM25m_qa"] + [
            item for _, _, flag in FIELDS if flag for item in (flag if isinstance(flag, tuple) else (flag,))]
        cols = list(dict.fromkeys(cols))
        frame = pd.read_parquet(path, columns=cols)
        frame = frame[frame.source_station_id.isin(sites)].sort_values(["source_station_id", "utc_timestamp"])
        expected_hours = 8784 if year == 2024 else 8760
        if len(frame) != 25 * expected_hours or frame.duplicated(["source_station_id", "utc_timestamp"]).any():
            raise ValueError("source-hour key mismatch")
        for source, variable, flag in FIELDS:
            if flag is None:
                output.append({"year": year, "source": source, "variable": variable,
                    "station_codes": 25, "hours_per_station": expected_hours, "observed_station_hours": "",
                    "sites_with_any_observation": "", "joint_pm25_observed_station_hours": "",
                    "joint_pm25_R_station_hours": "", "longest_network_all_missing_run_hours": "",
                    "longest_site_missing_run_hours": "", "longest_measuring_site_missing_run_hours": "",
                    "status": "NOT_ACQUIRED",
                    "source_file": "", "filter_rule": "CDS sample blocked; no ERA5 data fabricated"})
                continue
            observed = frame[list(flag)].fillna(False).astype(bool).all(axis=1) if isinstance(flag, tuple) else frame[flag].fillna(False).astype(bool)
            sites_any = frame.loc[observed, "source_station_id"].nunique()
            network = frame.assign(mask_observed=observed).groupby("utc_timestamp", sort=True)["mask_observed"].any()
            site_runs = []
            for _, group in frame.groupby("source_station_id", sort=False):
                mask = (group[list(flag)].fillna(False).astype(bool).all(axis=1) if isinstance(flag, tuple)
                        else group[flag].fillna(False).astype(bool))
                site_runs.append((bool(mask.any()), longest_false_run(mask.to_numpy())))
            longest_site = max(length for _, length in site_runs)
            longest_measuring_site = max((length for any_value, length in site_runs if any_value), default="")
            output.append({"year": year, "source": source, "variable": variable,
                "station_codes": 25, "hours_per_station": expected_hours,
                "observed_station_hours": int(observed.sum()), "sites_with_any_observation": sites_any,
                "joint_pm25_observed_station_hours": int((observed & frame.PM25m_observed).sum()),
                "joint_pm25_R_station_hours": int((observed & frame.PM25m_qa.eq("R")).sum()),
                "longest_network_all_missing_run_hours": longest_false_run(network.to_numpy()),
                "longest_site_missing_run_hours": longest_site,
                "longest_measuring_site_missing_run_hours": longest_measuring_site,
                "status": "ARCHIVED_RETROSPECTIVE_MASK", "source_file": str(path.relative_to(ROOT)),
                "filter_rule": "L0C Tier A+B R-screen 25 source codes; UTC hour; existing source-specific observed masks; no imputation; not operational availability"})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(output[0]), lineterminator="\n")
        writer.writeheader(); writer.writerows(output)
    print("coverage rows", len(output), "for", len(sites), "candidate site codes")


if __name__ == "__main__":
    run()
