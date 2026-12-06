#!/usr/bin/env python3
"""Aggregate verified LAQN raw-CSV observation counts without model fitting."""
import csv
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "historical_acquisition"


def summarize():
    source = pd.read_csv(OUT / "source_inventory.csv", keep_default_na=False)
    form = pd.read_csv(OUT / "station_species_form_inventory.csv", keep_default_na=False)
    assert not source.empty
    if (source["request_duplicate_site_species_timestamps"].astype(int) > 0).any():
        raise ValueError("duplicate source site/species UTC hours need adjudication before coverage aggregation")
    source["year"] = source["year"].astype(int)
    metrics = ["record_rows", "observed_rows", "blank_value_rows", "ratified_observed_rows",
               "provisional_observed_rows", "unknown_quality_observed_rows", "negative_observed_rows",
               "negative_ratified_rows", "negative_provisional_rows"]
    for col in metrics + ["max_internal_missing_hours", "max_calendar_missing_hours"]:
        source[col] = source[col].astype(int)
    assert (source["observed_rows"] == source[["ratified_observed_rows", "provisional_observed_rows",
                                             "unknown_quality_observed_rows"]].sum(axis=1)).all()
    assert (source["record_rows"] == source["observed_rows"] + source["blank_value_rows"]).all()

    keys = ["site_code", "source_species_code", "source_species_label", "year"]
    station = source.groupby(keys, as_index=False)[metrics].sum()
    gap = source.groupby(keys, as_index=False)[["max_internal_missing_hours", "max_calendar_missing_hours"]].max()
    station = station.merge(gap, on=keys, validate="one_to_one")
    firstlast = source[source["observed_rows"] > 0].groupby(keys).agg(
        first_observed_timestamp_source=("first_observed_timestamp_source", "min"),
        last_observed_timestamp_source=("last_observed_timestamp_source", "max")).reset_index()
    station = station.merge(firstlast, on=keys, how="left", validate="one_to_one")
    station["first_observed_timestamp_source"] = station["first_observed_timestamp_source"].fillna("")
    station["last_observed_timestamp_source"] = station["last_observed_timestamp_source"].fillna("")
    units = source.groupby(keys)["original_unit"].agg(lambda s: "|".join(sorted(set(s)))).reset_index()
    station = station.merge(units, on=keys, validate="one_to_one")
    meta_fields = ["site_code", "source_species_code", "site_name", "site_type", "local_authority",
                   "latitude", "longitude", "site_opened", "site_closed", "source_species_label"]
    meta = form[meta_fields].rename(columns={"source_species_label": "source_form_species_label"})
    station = station.merge(meta, on=["site_code", "source_species_code"], how="left", validate="many_to_one")
    station["data_source"] = "source_inventory.csv → hashed LAQN manual CSVs in acquisition_manifest.csv"
    station["filter_rule"] = "finite numeric original Value; negative values retained; R/P/unknown kept separate; blank rows excluded from observed count"
    station["longest_contiguous_blank_rows"] = "NOT_COMPUTED_FROM_RETURNED_ROWS; max missing hours uses timestamps between numeric observations"
    station.to_csv(OUT / "station_year_coverage.csv", index=False)

    active = station[station["observed_rows"] > 0].copy()
    active["exact_coordinate_key"] = active["latitude"].astype(str) + "|" + active["longitude"].astype(str)
    pollutant = active.groupby(["source_species_code", "source_species_label", "year"], as_index=False)[metrics].sum()
    stations = active.groupby(["source_species_code", "source_species_label", "year"])["site_code"].nunique().reset_index(name="stations_with_observations")
    pollutant = pollutant.merge(stations, on=["source_species_code", "source_species_label", "year"])
    points = active.groupby(["source_species_code", "source_species_label", "year"])["exact_coordinate_key"].nunique().reset_index(name="distinct_exact_coordinate_points_with_observations")
    pollutant = pollutant.merge(points, on=["source_species_code", "source_species_label", "year"])
    geo = active.groupby(["source_species_code", "source_species_label", "year"]).agg(
        min_latitude=("latitude", "min"), max_latitude=("latitude", "max"),
        min_longitude=("longitude", "min"), max_longitude=("longitude", "max"),
        first_observed_timestamp_source=("first_observed_timestamp_source", "min"),
        last_observed_timestamp_source=("last_observed_timestamp_source", "max"),
        units_seen=("original_unit", lambda s: "|".join(sorted(set("|".join(s).split("|")))))).reset_index()
    pollutant = pollutant.merge(geo, on=["source_species_code", "source_species_label", "year"], validate="one_to_one")
    pollutant["data_source"] = "station_year_coverage.csv → hashed LAQN manual CSVs"
    pollutant["filter_rule"] = "finite numeric original Value at distinct LAQN site code; no PM25/FINE merge; negative values retained"
    pollutant.to_csv(OUT / "pollutant_year_coverage.csv", index=False)

    ss = active.groupby(["site_code", "source_species_code", "source_species_label"], as_index=False).agg(
        years_with_observations=("year", "nunique"), observed_rows=("observed_rows", "sum"),
        first_observed_timestamp_source=("first_observed_timestamp_source", "min"),
        last_observed_timestamp_source=("last_observed_timestamp_source", "max"))
    ss = ss.rename(columns={"source_species_label": "returned_species_label"})
    gaps = []
    for (site, code), group in active.groupby(["site_code", "source_species_code"]):
        group = group.sort_values("year")
        internal = int(group["max_internal_missing_hours"].max())
        intervals = [(pd.Timestamp(r.first_observed_timestamp_source), pd.Timestamp(r.last_observed_timestamp_source))
                     for r in group.itertuples()]
        cross = [int((intervals[i][0]-intervals[i-1][1]).total_seconds()//3600)-1 for i in range(1, len(intervals))]
        longest = max([internal]+cross)
        start = pd.Timestamp("2016-01-01", tz="UTC")
        end_hour = pd.Timestamp("2025-12-31 23:00", tz="UTC")
        calendar = max(longest, int((intervals[0][0]-start).total_seconds()//3600),
                       int((end_hour-intervals[-1][1]).total_seconds()//3600))
        gaps.append({"site_code": site, "source_species_code": code,
                     "longest_internal_gap_hours_2016_2025": longest,
                     "longest_calendar_gap_hours_2016_2025": calendar})
    ss = ss.merge(pd.DataFrame(gaps), on=["site_code", "source_species_code"], how="left", validate="one_to_one")
    ss = meta.merge(ss, on=["site_code", "source_species_code"], how="left", validate="one_to_one")
    for col in ("years_with_observations", "observed_rows"):
        ss[col] = ss[col].fillna(0).astype(int)
    for col in ("returned_species_label", "first_observed_timestamp_source", "last_observed_timestamp_source"):
        ss[col] = ss[col].fillna("")
    met_codes = {"WSPD", "WDIR", "BP", "TMP", "RAIN", "SOLR", "RHUM"}
    ss["species_category"] = ss["source_species_code"].map(lambda c: "METEOROLOGY_METADATA_ONLY" if c in met_codes else "POLLUTANT_OR_PARTICULATE")
    ss["acquisition_status"] = ss.apply(lambda r: "NOT_REQUESTED_METEOROLOGY" if r["source_species_code"] in met_codes else
                                         "OBSERVED" if r["observed_rows"] > 0 else "NO_NUMERIC_HOURLY_VALUES_2016_2025", axis=1)
    ss["data_source"] = "station_species_form_inventory.csv and station_year_coverage.csv → hashed LAQN manual CSVs"
    ss["filter_rule"] = "all site-form species codes; pollutant observed count uses finite numeric original Value; meteorology inventoried only"
    ss.to_csv(OUT / "station_species_inventory.csv", index=False)

    quality = station[["site_code", "source_species_code", "source_species_label", "year", "record_rows", "observed_rows",
                       "ratified_observed_rows", "provisional_observed_rows", "unknown_quality_observed_rows",
                       "negative_observed_rows", "negative_ratified_rows", "negative_provisional_rows",
                       "data_source", "filter_rule"]].copy()
    quality.to_csv(OUT / "data_quality_summary.csv", index=False)
    print("station-year rows", len(station), "pollutant-year rows", len(pollutant),
          "observed values", int(source["observed_rows"].sum()), "sites", active["site_code"].nunique(),
          "species labels", sorted(active["source_species_label"].unique()), flush=True)


def joint():
    import numpy as np

    manifest = pd.read_csv(OUT / "acquisition_manifest.csv", keep_default_na=False)
    source = pd.read_csv(OUT / "source_inventory.csv", keep_default_na=False)
    maps = {}
    for rid, block in source.groupby("request_id"):
        pairs = block[["source_species_label", "source_species_code"]].drop_duplicates()
        maps[rid] = dict(zip(pairs["source_species_label"], pairs["source_species_code"]))
    by_site = defaultdict(list)
    for r in manifest.to_dict("records"):
        if r["status"] == "SAVED":
            by_site[r["site_code"]].append((ROOT / r["local_path"], r["request_id"]))
    species = ["PM25m", "PM10m", "NO2m", "SO2m", "COm"]
    combinations = {"PM2.5": ["PM25m"], "PM2.5+PM10": ["PM25m", "PM10m"],
                    "PM2.5+NO2": ["PM25m", "NO2m"], "PM2.5+PM10+NO2": ["PM25m", "PM10m", "NO2m"],
                    "Bengaluru pollutant channels": species}
    start = pd.Timestamp("2016-01-01", tz="UTC")
    end = pd.Timestamp("2026-01-01", tz="UTC")
    hours = int((end-start).total_seconds() // 3600)
    years = pd.date_range(start, end, freq="h", inclusive="left").year.to_numpy()
    rows = []
    for si, (site, paths) in enumerate(sorted(by_site.items()), 1):
        masks = {s: np.zeros((2, hours), dtype=bool) for s in species}
        for path, rid in paths:
            for frame in pd.read_csv(path, usecols=["Species", "ReadingDateTime", "Value", "Provisional or Ratified"],
                                     chunksize=250000, keep_default_na=False):
                frame["source_code"] = frame["Species"].map(maps[rid])
                frame = frame[frame["source_code"].isin(species) & frame["Value"].ne("")]
                if frame.empty:
                    continue
                dt = pd.to_datetime(frame["ReadingDateTime"], format="%d/%m/%Y %H:%M", errors="raise").dt.tz_localize("UTC")
                idx = ((dt-start).dt.total_seconds() // 3600).astype("int64").to_numpy()
                if ((idx < 0) | (idx >= hours)).any():
                    raise ValueError(f"timestamp outside window in {path}")
                status = frame["Provisional or Ratified"].to_numpy()
                for s in species:
                    use = frame["source_code"].to_numpy() == s
                    masks[s][1, idx[use & np.isin(status, ["R", "P"])]] = True
                    masks[s][0, idx[use & (status == "R")]] = True
        for y in range(2016, 2026):
            ym = years == y
            for policy, layer in (("R_ONLY", 0), ("R_PLUS_P", 1)):
                for name, needed in combinations.items():
                    joint_mask = np.logical_and.reduce([masks[s][layer] for s in needed])
                    rows.append({"site_code": site, "year": y, "quality_policy": policy,
                                 "feature_combination": name, "hours_in_year": int(ym.sum()),
                                 "joint_observed_hours": int((joint_mask & ym).sum()),
                                 "data_source": "hashed LAQN manual CSVs listed in acquisition_manifest.csv",
                                 "filter_rule": "finite original numeric Value at exact source codes PM25m/PM10m/NO2m/SO2m/COm as needed; no FINE/DUSTm merge; R_ONLY or R_PLUS_P; same-site same-hour intersection"})
        if si % 20 == 0 or si == len(by_site):
            print("joint availability", si, len(by_site), flush=True)
    pd.DataFrame(rows).to_csv(OUT / "joint_feature_availability.csv", index=False)


def reconcile():
    prior = pd.read_csv(ROOT / "results/gate_l0b/quality_station_year.csv", keep_default_na=False)
    current = pd.read_csv(OUT / "station_year_coverage.csv", keep_default_na=False)
    current = current[(current["source_species_code"] == "PM25m") & current["year"].between(2022, 2025)]
    m = prior.merge(current, on=["site_code", "year"], how="left", validate="one_to_one")
    for col in ("observed_rows", "ratified_observed_rows", "provisional_observed_rows",
                "negative_observed_rows", "negative_ratified_rows", "negative_provisional_rows"):
        m[col] = m[col].fillna(0).astype(int)
    m["new_nonnegative_hours"] = m["observed_rows"] - m["negative_observed_rows"]
    m["new_ratified_nonnegative_hours"] = m["ratified_observed_rows"] - m["negative_ratified_rows"]
    m["new_provisional_nonnegative_hours"] = m["provisional_observed_rows"] - m["negative_provisional_rows"]
    m["delta_nonnegative"] = m["new_nonnegative_hours"] - m["csv_nonnegative_hours"]
    m["delta_ratified"] = m["new_ratified_nonnegative_hours"] - m["api_matched_ratified"]
    m["delta_provisional"] = m["new_provisional_nonnegative_hours"] - m["api_matched_provisional"]
    cols = ["site_code", "year", "csv_nonnegative_hours", "new_nonnegative_hours", "delta_nonnegative",
            "api_matched_ratified", "new_ratified_nonnegative_hours", "delta_ratified",
            "api_matched_provisional", "new_provisional_nonnegative_hours", "delta_provisional"]
    result = m[cols].copy()
    result["data_source"] = "gate_l0b/quality_station_year.csv versus historical_acquisition/station_year_coverage.csv"
    result["filter_rule"] = "PM25m original numeric Value >=0; L0B API-matched R/P versus new manual CSV R/P; source may have changed after ratification"
    result.to_csv(OUT / "l0b_reconciliation.csv", index=False)
    print("reconciled rows", len(result), "new zero-observation rows", int(result["new_nonnegative_hours"].eq(0).sum()),
          "changed nonnegative", int(result["delta_nonnegative"].fillna(0).ne(0).sum()), flush=True)


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=("summarize", "joint", "reconcile"))
    a = p.parse_args()
    globals()[a.action]()
