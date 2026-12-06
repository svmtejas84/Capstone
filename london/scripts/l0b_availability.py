#!/usr/bin/env python3
"""Data-only availability diagnostics for the frozen L0 coverage candidates."""
import argparse
import csv
import json
import math
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
L0 = ROOT / "results" / "gate_l0"
OUT = ROOT / "results" / "gate_l0b"
RAW = ROOT / "data" / "raw" / "laqn"
START = datetime(2022, 1, 1)
END = datetime(2026, 1, 1)
N = int((END - START).total_seconds() // 3600)
HORIZONS = (1, 3, 6, 12, 24)


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def history12(available):
    """True at origin t iff observations exist at t-11 through t, inclusive."""
    cumulative = np.concatenate(([0], np.cumsum(available.astype(np.int32))))
    result = np.zeros(len(available), dtype=bool)
    result[11:] = cumulative[12:] - cumulative[:-12] == 12
    return result


def build_matrix():
    with (L0 / "station_eligibility.csv").open() as f:
        candidates = [r for r in csv.DictReader(f) if r["two_year_hour_coverage_candidate"] == "YES"]
    codes = [r["site_code"] for r in candidates]
    assert len(codes) == 35 and len(set(codes)) == 35
    matrix = np.zeros((len(codes), N), dtype=bool)
    for i, station in enumerate(candidates):
        code = station["site_code"]
        for year in range(2022, 2026):
            path = RAW / f"{code}_{year}.json"
            if not path.exists():
                raise FileNotFoundError(path)
            data = json.loads(path.read_bytes())["RawAQData"].get("Data", [])
            if isinstance(data, dict):
                data = [data]
            for row in data or []:
                try:
                    timestamp = datetime.strptime(row.get("@MeasurementDateGMT", ""), "%Y-%m-%d %H:%M:%S")
                    value = float(row.get("@Value", "nan"))
                except (ValueError, TypeError):
                    continue
                if not (START <= timestamp < END and math.isfinite(value) and value >= 0):
                    continue
                offset = int((timestamp - START).total_seconds() // 3600)
                if START + timedelta(hours=offset) != timestamp:
                    raise ValueError(f"non-hour timestamp: {code} {timestamp}")
                matrix[i, offset] = True
        expected = int(station["four_year_observed_hours"])
        actual = int(matrix[i].sum())
        if actual != expected:
            raise AssertionError(f"L0 mismatch for {code}: {actual} != {expected}")
    assert int(matrix.sum()) == 916633
    return candidates, matrix


def report():
    candidates, matrix = build_matrix()
    OUT.mkdir(parents=True, exist_ok=True)
    codes = [r["site_code"] for r in candidates]
    monthly = []
    concurrent_monthly = []
    hourly = []
    counts = matrix.sum(axis=0)
    for hour in range(N):
        timestamp = START + timedelta(hours=hour)
        hourly.append({"utc_hour_start": timestamp.isoformat() + "Z", "simultaneously_observed_stations": int(counts[hour])})
    write_csv(OUT / "concurrent_utc_hour.csv", hourly)
    distribution = Counter(int(x) for x in counts)
    write_csv(OUT / "concurrent_distribution.csv", [
        {"simultaneous_stations": n, "utc_hours": distribution[n], "fraction_of_all_utc_hours": f"{distribution[n]/N:.8f}"}
        for n in range(len(codes) + 1)
    ])
    for year in range(2022, 2026):
        for month in range(1, 13):
            first = datetime(year, month, 1)
            last = datetime(year + (month == 12), month % 12 + 1, 1)
            start = int((first - START).total_seconds() // 3600)
            end = int((last - START).total_seconds() // 3600)
            segment = counts[start:end]
            concurrent_monthly.append({"year": year, "month": month, "utc_hours": end - start,
                                       "mean_simultaneous": f"{np.mean(segment):.4f}", "median_simultaneous": float(np.median(segment)),
                                       "min_simultaneous": int(np.min(segment)), "max_simultaneous": int(np.max(segment)),
                                       "hours_at_least_20": int(np.count_nonzero(segment >= 20)),
                                       "hours_at_least_30": int(np.count_nonzero(segment >= 30))})
            for i, code in enumerate(codes):
                observed = int(matrix[i, start:end].sum())
                monthly.append({"site_code": code, "year": year, "month": month, "calendar_utc_hours": end - start,
                                "observed_nonnegative_hours": observed,
                                "calendar_availability_fraction": f"{observed/(end-start):.6f}"})
    write_csv(OUT / "station_monthly_availability.csv", monthly)
    write_csv(OUT / "concurrent_monthly.csv", concurrent_monthly)
    windows = []
    horizons = []
    for i, code in enumerate(codes):
        mask = matrix[i]
        complete = history12(mask)
        windows.append({"site_code": code, "observed_hours": int(mask.sum()),
                        "complete_12h_origins": int(complete.sum()), "eligible_origin_hours": N - 11,
                        "complete_12h_fraction": f"{complete.sum()/(N-11):.6f}"})
        for h in HORIZONS:
            target = mask[h:]
            history = complete[:-h]
            horizons.append({"site_code": code, "horizon_hours": h, "possible_origins_within_2022_2025": N - h,
                             "observed_targets": int(target.sum()),
                             "target_fraction": f"{target.mean():.6f}",
                             "complete_12h_history_origins": int(history.sum()),
                             "complete_history_and_observed_target": int(np.count_nonzero(history & target)),
                             "conditional_target_fraction": f"{np.count_nonzero(history & target)/history.sum():.6f}" if history.sum() else ""})
    write_csv(OUT / "station_12h_windows.csv", windows)
    write_csv(OUT / "station_horizon_targets.csv", horizons)
    summary = {"utc_hours": N, "stations": len(codes), "observed_station_hours": int(matrix.sum()),
               "simultaneous_mean": float(np.mean(counts)), "simultaneous_median": float(np.median(counts)),
               "simultaneous_min": int(np.min(counts)), "simultaneous_max": int(np.max(counts)),
               "hours_at_least_20": int(np.count_nonzero(counts >= 20)),
               "hours_at_least_30": int(np.count_nonzero(counts >= 30)),
               "sum_complete_12h_origins": sum(int(r["complete_12h_origins"]) for r in windows),
               "numpy_version": np.__version__}
    (OUT / "availability_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


def self_test():
    x = np.array([0] + [1] * 12 + [0] + [1] * 12, dtype=bool)
    result = history12(x)
    assert np.flatnonzero(result).tolist() == [12, 25]
    assert N == 35064
    print("history-window and calendar tests passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("report", "self-test"))
    args = parser.parse_args()
    self_test() if args.action == "self-test" else report()
