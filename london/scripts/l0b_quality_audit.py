#!/usr/bin/env python3
"""Compare LAQN API PM2.5 observations to official CSV P/R flags by UTC hour."""
import csv
import json
import math
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
L0 = ROOT / "results" / "gate_l0"
OUT = ROOT / "results" / "gate_l0b"
API = ROOT / "data" / "raw" / "laqn"
CSV = ROOT / "data" / "raw" / "l0b_quality"


def api_hours(code, year):
    data = json.loads((API / f"{code}_{year}.json").read_bytes())["RawAQData"].get("Data", [])
    if isinstance(data, dict):
        data = [data]
    hours = {}
    for row in data or []:
        try:
            date = datetime.strptime(row["@MeasurementDateGMT"], "%Y-%m-%d %H:%M:%S")
            value = float(row["@Value"])
        except (KeyError, ValueError, TypeError):
            continue
        if date.year == year and math.isfinite(value) and value >= 0:
            if date in hours and hours[date] != value:
                raise ValueError(f"duplicate API hour with conflicting values {code} {date}")
            hours[date] = value
    return hours


def csv_hours(code, year):
    path = CSV / f"{code}_{year}.csv"
    if not path.exists():
        return None, Counter()
    hours = {}
    extras = Counter()
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        expected = ["Site", "Species", "ReadingDateTime", "Value", "Units", "Provisional or Ratified"]
        if reader.fieldnames != expected:
            raise ValueError(f"unexpected headers {path}: {reader.fieldnames}")
        for row in reader:
            if not row["ReadingDateTime"]:
                extras["blank_datetime"] += 1
                continue
            date = datetime.strptime(row["ReadingDateTime"], "%d/%m/%Y %H:%M")
            if date.year != year:
                extras["outside_year"] += 1
                continue
            if row["Site"] != code or row["Species"] not in ("PM2.5", "PM25"):
                extras["unexpected_site_or_species"] += 1
                continue
            try:
                value = float(row["Value"])
            except ValueError:
                value = None
            flag = row["Provisional or Ratified"].strip().upper()
            if date in hours:
                extras["duplicate_csv_hour"] += 1
            hours[date] = (value, flag, row["Units"])
    return hours, extras


def main():
    with (L0 / "station_eligibility.csv").open() as f:
        candidates = [r for r in csv.DictReader(f) if r["two_year_hour_coverage_candidate"] == "YES"]
    assert len(candidates) == 35
    years = []
    for station in candidates:
        code = station["site_code"]
        for year in range(2022, 2026):
            api = api_hours(code, year)
            published, extras = csv_hours(code, year)
            if published is None:
                years.append({"site_code": code, "year": year, "api_nonnegative_hours": len(api), "csv_file_status": "MISSING"})
                continue
            flags = Counter()
            value_disagreements = 0
            units = Counter()
            for date, value in api.items():
                if date not in published:
                    flags["NO_CSV_HOUR"] += 1
                    continue
                csv_value, flag, unit = published[date]
                units[unit] += 1
                flags[flag if flag else "BLANK_FLAG"] += 1
                if csv_value is None or not math.isfinite(csv_value) or abs(csv_value - value) > 0.11:
                    value_disagreements += 1
            csv_nonnegative = sum(v is not None and math.isfinite(v) and v >= 0 for v, _, _ in published.values())
            negative_by_flag = Counter(flag if flag else "BLANK_FLAG" for v, flag, _ in published.values()
                                       if v is not None and math.isfinite(v) and v < 0)
            years.append({"site_code": code, "year": year, "api_nonnegative_hours": len(api), "csv_file_status": "SAVED",
                          "csv_rows_in_year": len(published), "csv_nonnegative_hours": csv_nonnegative,
                          "api_matched_ratified": flags["R"], "api_matched_provisional": flags["P"],
                          "api_matched_unknown_flag": len(api) - flags["R"] - flags["P"],
                          "api_hours_absent_from_csv": flags["NO_CSV_HOUR"],
                          "api_csv_value_disagreements_gt_0_11": value_disagreements,
                          "csv_negative_hours": sum(negative_by_flag.values()),
                          "csv_negative_ratified": negative_by_flag["R"], "csv_negative_provisional": negative_by_flag["P"],
                          "csv_other_flags": ";".join(f"{k}:{v}" for k, v in flags.items() if k not in ("R", "P", "NO_CSV_HOUR")),
                          "units": ";".join(f"{k}:{v}" for k, v in units.items()),
                          "csv_duplicates": extras["duplicate_csv_hour"],
                          "csv_unexpected_site_or_species": extras["unexpected_site_or_species"]})
    OUT.mkdir(parents=True, exist_ok=True)
    columns = list(years[-1])
    with (OUT / "quality_station_year.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(years)
    print(json.dumps({k: sum(int(r.get(k, 0) or 0) for r in years) for k in (
        "api_nonnegative_hours", "api_matched_ratified", "api_matched_provisional", "api_matched_unknown_flag",
        "api_hours_absent_from_csv", "api_csv_value_disagreements_gt_0_11", "csv_negative_hours", "csv_negative_ratified")}, indent=2))
    print("missing CSV files", sum(r["csv_file_status"] == "MISSING" for r in years))


if __name__ == "__main__":
    main()
