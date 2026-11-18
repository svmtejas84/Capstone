#!/usr/bin/env python3
"""Reproduce L0C evidence tiers and mask-only feasibility diagnostics."""
import argparse
import csv
import math
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from l0b_availability import START, N, HORIZONS, build_matrix

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "gate_l0c"
L0B = ROOT / "results" / "gate_l0b"
RAW = ROOT / "data" / "raw" / "l0b_quality"
SCREEN = 17520
SRC = "LAQN official hourly CSV (london/results/gate_l0b/quality_csv_manifest.csv), matched to L0 API PM25"
EVIDENCE = "L0/L0B inventories; LAQN 2022 Table 8; current LAQN/Defra pages; official CSV R/P flags"


def write_csv(name, rows):
    if not rows:
        raise ValueError(name + " has no rows")
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def canonical_family(value):
    if value in ("FDAS", "FIDAS"):
        return "FIDAS"
    if value in ("BAMH", "BAM"):
        return "BAM"
    return value or "UNKNOWN"


def read_metadata():
    with (L0B / "station_eligibility_l0b.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len({r["site_code"] for r in rows}) == 35
    return rows


def read_masks(meta):
    """Codes: 0 absent, 1 ratified, 2 provisional, 3 numeric with other/blank flag."""
    status = np.zeros((len(meta), N), dtype=np.uint8)
    negatives = np.zeros((len(meta), N), dtype=np.uint8)
    extras = Counter()
    for i, row in enumerate(meta):
        code = row["site_code"]
        for year in range(2022, 2026):
            path = RAW / f"{code}_{year}.csv"
            with path.open(newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                assert reader.fieldnames == ["Site", "Species", "ReadingDateTime", "Value", "Units", "Provisional or Ratified"]
                for obs in reader:
                    stamp = obs["ReadingDateTime"]
                    if not stamp:
                        continue
                    date = datetime(int(stamp[6:10]), int(stamp[3:5]), int(stamp[0:2]), int(stamp[11:13]))
                    if date.year != year:
                        extras["endpoint_next_year"] += 1
                        continue
                    assert obs["Site"] == code and obs["Species"] in ("PM2.5", "PM25")
                    try:
                        value = float(obs["Value"])
                    except ValueError:
                        continue
                    if not math.isfinite(value):
                        continue
                    offset = int((date - START).total_seconds() // 3600)
                    flag = obs["Provisional or Ratified"].strip().upper()
                    flag_code = {"R": 1, "P": 2}.get(flag, 3)
                    destination = status if value >= 0 else negatives
                    if status[i, offset] or negatives[i, offset]:
                        raise ValueError(f"duplicate numeric CSV observation {code} {date}")
                    destination[i, offset] = flag_code
    assert np.count_nonzero(status == 1) == 835395
    assert np.count_nonzero(status == 2) == 81238
    assert np.count_nonzero(status == 3) == 0
    assert np.count_nonzero(negatives == 1) == 5511
    assert np.count_nonzero(negatives == 2) == 16
    l0_sites, l0_matrix = build_matrix()
    assert [r["site_code"] for r in l0_sites] == [r["site_code"] for r in meta]
    assert np.array_equal(status > 0, l0_matrix), "L0 and official CSV hourly masks differ"
    with (L0B / "quality_station_year.csv").open() as f:
        rows = list(csv.DictReader(f))
    for i, site in enumerate(meta):
        for year in range(2022, 2026):
            first = datetime(year, 1, 1)
            last = datetime(year + 1, 1, 1)
            a = int((first - START).total_seconds() // 3600)
            b = int((last - START).total_seconds() // 3600)
            q = next(r for r in rows if r["site_code"] == site["site_code"] and int(r["year"]) == year)
            assert int(np.count_nonzero(status[i, a:b] == 1)) == int(q["api_matched_ratified"])
            assert int(np.count_nonzero(status[i, a:b] == 2)) == int(q["api_matched_provisional"])
    return status, negatives, extras


def tier_for(site):
    historical = canonical_family(site["reported_2022_pm25_family"])
    laqn = canonical_family(site["current_LAQN_page_family_not_historical"])
    defra = canonical_family(site["current_Defra_page_family_not_historical"])
    conflict = (historical != "UNKNOWN" and laqn != "UNKNOWN" and historical != laqn) or (
        historical != "UNKNOWN" and defra != "UNKNOWN" and historical != defra) or (
        laqn != "UNKNOWN" and defra != "UNKNOWN" and laqn != defra)
    if historical == "UNKNOWN":
        return "C", "No 2022 PM25 family in LAQN Table 8; later dated family/model record absent" + ("; current providers disagree" if conflict else "")
    if conflict:
        return "C", "Published family labels differ and the change/overlap dates are undocumented"
    return "B", "2022 PM25 family documented and present label does not contradict it; full model/configuration timeline absent"


def gap_stats(mask):
    idx = np.flatnonzero(mask)
    if not len(idx):
        return {"first_utc": "", "last_utc": "", "max_internal_gap_hours": "", "max_calendar_gap_hours": N,
                "gaps_at_least_168h": 0, "gaps_at_least_720h": 0}
    gaps = np.diff(idx) - 1
    calendar_gaps = np.diff(np.concatenate(([-1], idx, [N]))) - 1
    return {"first_utc": (START + timedelta(hours=int(idx[0]))).isoformat() + "Z",
            "last_utc": (START + timedelta(hours=int(idx[-1]))).isoformat() + "Z",
            "max_internal_gap_hours": int(gaps.max()) if len(gaps) else 0,
            "max_calendar_gap_hours": int(calendar_gaps.max()),
            "gaps_at_least_168h": int(np.count_nonzero(gaps >= 168)),
            "gaps_at_least_720h": int(np.count_nonzero(gaps >= 720))}


def station_tables(meta, status, negatives):
    evidence_rows, eligibility_rows, coverage_rows, monthly_rows = [], [], [], []
    tiers = []
    for i, site in enumerate(meta):
        code = site["site_code"]
        tier, reason = tier_for(site)
        tiers.append(tier)
        r = status[i] == 1
        p = status[i] == 2
        both = r | p
        rn = int(r.sum())
        pn = int(p.sum())
        cn = int(both.sum())
        assert rn > 0, f"no ratified evidence for {code}"
        assert cn == int(site["coverage_2022_2025_observed_nonnegative_hours"])
        evidence_rows.append({"site_code": code, "tier_proposed": tier, "tier_reason": reason,
                              "2022_report_pm25_family": site["reported_2022_pm25_family"],
                              "current_LAQN_family_not_historical": site["current_LAQN_page_family_not_historical"],
                              "current_Defra_family_not_historical": site["current_Defra_page_family_not_historical"],
                              "historical_manufacturer": "UNKNOWN", "historical_exact_model": "UNKNOWN",
                              "historical_model_operating_interval": "UNKNOWN", "historical_equivalence_certificate": "UNKNOWN",
                              "historical_fidas_method_11": "UNKNOWN" if canonical_family(site["reported_2022_pm25_family"]) == "FIDAS" else "NOT_ESTABLISHED_FOR_FULL_PERIOD",
                              "2022_annual_report_fidas_correction": site["published_2022_annual_fidas_correction"],
                              "correction_applied_to_hourly_API_series": "UNKNOWN",
                              "ratified_nonnegative_hours": rn, "provisional_nonnegative_hours": pn,
                              "documented_incompatibility": "NONE_IDENTIFIED_FOR_PM25_SERIES",
                              "remaining_unknowns": "dated model/replacement history; station-level equivalence; hourly correction; provisional fate; negative-reading rule",
                              "historical_source": site["reported_2022_pm25_family_evidence"],
                              "current_page_source": site["current_LAQN_page_source_url"],
                              "quality_source": "quality_csv_manifest.csv;quality_station_year.csv",
                              "data_source": EVIDENCE,
                              "filter_rule": "35 L0 coverage candidates; tier B requires 2022 family, at least one R hour, no contradictory known family label; otherwise C; A requires full dated method and QA evidence"})
        eligibility_rows.append({"site_code": code, "station_name": site["site_name"], "site_type": site["site_type"],
                                 "local_authority": site["local_authority"], "latitude": site["latitude"], "longitude": site["longitude"],
                                 "tier_proposed": tier, "coverage_screen_hours": SCREEN,
                                 "ratified_nonnegative_hours": rn, "ratified_plus_provisional_nonnegative_hours": cn,
                                 "unknown_quality_nonnegative_hours": int(np.count_nonzero(status[i] == 3)),
                                 "ratified_only_coverage_pass": "YES" if rn >= SCREEN else "NO",
                                 "combined_coverage_pass": "YES" if cn >= SCREEN else "NO",
                                 "tier_A_ratified_coverage_pass": "YES" if tier == "A" and rn >= SCREEN else "NO",
                                 "tier_A_plus_B_ratified_coverage_pass": "YES" if tier in ("A", "B") and rn >= SCREEN else "NO",
                                 "tier_A_plus_B_combined_coverage_pass": "YES" if tier in ("A", "B") and cn >= SCREEN else "NO",
                                 "primary_inclusion_approved": "NO_SUPERVISOR_DECISION", "data_source": SRC + "; station_eligibility_l0b.csv",
                                 "filter_rule": "finite nonnegative numeric PM25; 17,520 distinct UTC hours; R-only versus R+P; tier separate"})
        r_year, c_year = {}, {}
        for year in range(2022, 2026):
            a = int((datetime(year, 1, 1) - START).total_seconds() // 3600)
            b = int((datetime(year + 1, 1, 1) - START).total_seconds() // 3600)
            r_year[year] = int(r[a:b].sum())
            c_year[year] = int(both[a:b].sum())
            for month in range(1, 13):
                first = datetime(year, month, 1)
                last = datetime(year + (month == 12), month % 12 + 1, 1)
                x = int((first - START).total_seconds() // 3600)
                y = int((last - START).total_seconds() // 3600)
                monthly_rows.append({"site_code": code, "year": year, "month": month, "calendar_hours": y - x,
                                     "ratified_nonnegative_hours": int(r[x:y].sum()),
                                     "provisional_nonnegative_hours": int(p[x:y].sum()),
                                     "unknown_quality_nonnegative_hours": int(np.count_nonzero(status[i, x:y] == 3)),
                                     "data_source": SRC, "filter_rule": "finite nonnegative PM25, official R/P flag, calendar UTC month"})
        rg, cg = gap_stats(r), gap_stats(both)
        coverage_rows.append({"site_code": code, "tier_proposed": tier, "ratified_nonnegative_hours": rn,
                              "provisional_nonnegative_hours": pn, "combined_nonnegative_hours": cn,
                              **{f"ratified_{year}": r_year[year] for year in range(2022, 2026)},
                              **{f"combined_{year}": c_year[year] for year in range(2022, 2026)},
                              "ratified_years_with_any": sum(v > 0 for v in r_year.values()),
                              "combined_years_with_any": sum(v > 0 for v in c_year.values()),
                              "ratified_first_utc": rg["first_utc"], "ratified_last_utc": rg["last_utc"],
                              "combined_first_utc": cg["first_utc"], "combined_last_utc": cg["last_utc"],
                              "ratified_max_internal_gap_hours": rg["max_internal_gap_hours"],
                              "combined_max_internal_gap_hours": cg["max_internal_gap_hours"],
                              "ratified_max_calendar_gap_hours": rg["max_calendar_gap_hours"],
                              "combined_max_calendar_gap_hours": cg["max_calendar_gap_hours"],
                              "ratified_gaps_at_least_168h": rg["gaps_at_least_168h"],
                              "ratified_gaps_at_least_720h": rg["gaps_at_least_720h"],
                              "combined_gaps_at_least_168h": cg["gaps_at_least_168h"],
                              "combined_gaps_at_least_720h": cg["gaps_at_least_720h"],
                              "ratified_only_coverage_pass": "YES" if rn >= SCREEN else "NO",
                              "combined_coverage_pass": "YES" if cn >= SCREEN else "NO",
                              "ratified_negative_hours_sensitivity": int(np.count_nonzero(negatives[i] == 1)),
                              "provisional_negative_hours_sensitivity": int(np.count_nonzero(negatives[i] == 2)),
                              "data_source": SRC, "filter_rule": "finite nonnegative PM25; R-only and R+P; UTC years; internal gap excludes edges, calendar gap includes edges"})
    assert Counter(tiers) == Counter({"B": 27, "C": 8})
    write_csv("measurement_evidence_register.csv", evidence_rows)
    write_csv("station_eligibility_l0c.csv", eligibility_rows)
    write_csv("ratified_only_coverage.csv", coverage_rows)
    write_csv("monthly_quality_availability.csv", monthly_rows)
    return np.array(tiers), coverage_rows


def masks_for_policies(status, negatives, tiers):
    all35 = np.ones(len(tiers), dtype=bool)
    b = np.isin(tiers, ["A", "B"])
    a = tiers == "A"
    rq = np.count_nonzero(status == 1, axis=1) >= SCREEN
    return {
        "all35_R_plus_P": (all35, (status == 1) | (status == 2)),
        "all35_R_only": (all35, status == 1),
        "R_qualifying31_R_only": (rq, status == 1),
        "tier_A_R_only": (a, status == 1),
        "tier_A_plus_B_R_plus_P": (b, (status == 1) | (status == 2)),
        "tier_A_plus_B_R_only": (b, status == 1),
        "tier_A_plus_B_R_qualifying": (b & rq, status == 1),
    }


def policy_tables(status, negatives, tiers, policies):
    rows = []
    signed = {
        "all35_R_only_with_negative": (np.ones(len(tiers), dtype=bool), (status == 1) | (negatives == 1)),
        "all35_R_plus_P_with_negative": (np.ones(len(tiers), dtype=bool), (status > 0) | (negatives > 0)),
    }
    for name, (select, mask) in {**policies, **signed}.items():
        sub = mask[select]
        per = np.count_nonzero(sub, axis=1)
        yearly = []
        for year in range(2022, 2026):
            a = int((datetime(year, 1, 1) - START).total_seconds() // 3600)
            b = int((datetime(year + 1, 1, 1) - START).total_seconds() // 3600)
            yearly.append(int(sub[:, a:b].sum()))
        rows.append({"policy": name, "candidate_station_count": int(select.sum()),
                     "stations_meeting_17520": int(np.count_nonzero(per >= SCREEN)),
                     "observed_station_hours": int(sub.sum()),
                     "hours_2022": yearly[0], "hours_2023": yearly[1], "hours_2024": yearly[2], "hours_2025": yearly[3],
                     "negative_hours_included": int((sub & (negatives[select] > 0)).sum()),
                     "data_source": SRC,
                     "filter_rule": "distinct UTC hours; R/P from official CSV; nonnegative except explicit signed-negative sensitivity; no imputation"})
    write_csv("quality_policy_sensitivity.csv", rows)


def concurrency_tables(policies):
    summaries, distribution = [], []
    for name, (select, matrix) in policies.items():
        sub = matrix[select]
        counts = sub.sum(axis=0)
        hist = np.bincount(counts.astype(int), minlength=int(select.sum()) + 1)
        for n, hours in enumerate(hist):
            distribution.append({"policy": name, "simultaneous_stations": n, "utc_hours": int(hours),
                                 "fraction_of_35064_utc_hours": f"{hours/N:.8f}", "data_source": SRC,
                                 "filter_rule": "selected candidate set and R/P policy; finite nonnegative PM25; UTC hour"})
        summaries.append({"policy": name, "candidate_station_count": int(select.sum()),
                          "mean_concurrent": f"{counts.mean():.6f}", "median_concurrent": f"{np.median(counts):.2f}",
                          "p10_concurrent": f"{np.percentile(counts, 10):.2f}",
                          "p90_concurrent": f"{np.percentile(counts, 90):.2f}",
                          "min_concurrent": int(counts.min()), "max_concurrent": int(counts.max()),
                          **{f"pct_hours_at_least_{k}": f"{100*np.mean(counts >= k):.4f}" for k in (10, 15, 20, 25, 30)},
                          "data_source": SRC, "filter_rule": "selected station set and quality policy; finite nonnegative PM25; 35,064 UTC hours"})
    write_csv("concurrency_summary.csv", summaries)
    write_csv("concurrency_distribution.csv", distribution)


def rolling12_counts(mask):
    c = np.cumsum(mask.astype(np.int32), axis=1)
    counts = np.zeros(mask.shape, dtype=np.int16)
    counts[:, 11:] = c[:, 11:] - np.concatenate([np.zeros((mask.shape[0], 1), dtype=np.int32), c[:, :-12]], axis=1)
    return counts


def window_and_target_tables(policies):
    window_rows, window_distribution, target_rows = [], [], []
    for name, (select, matrix) in policies.items():
        sub = matrix[select]
        n = sub.shape[0]
        counts = rolling12_counts(sub)
        valid = counts[:, 11:]
        denom = n * (N - 11)
        hist = np.bincount(valid.ravel(), minlength=13) if denom else np.zeros(13, dtype=int)
        assert int(hist.sum()) == denom
        for k in range(13):
            window_distribution.append({"policy": name, "observed_hours_in_12h_history": k,
                                        "station_origin_pairs": int(hist[k]),
                                        "fraction_of_pairs": f"{hist[k]/denom:.8f}" if denom else "NA",
                                        "data_source": SRC,
                                        "filter_rule": "t>=11; preceding t-11 through t; no imputation; R/P policy per policy name"})
        window_rows.append({"policy": name, "candidate_station_count": n, "candidate_station_origins": denom,
                            "strict_12_of_12_origins": int(hist[12]),
                            "strict_fraction": f"{hist[12]/denom:.6f}" if denom else "NA",
                            "partial_1_to_11_origins": int(hist[1:12].sum()),
                            "partial_fraction": f"{hist[1:12].sum()/denom:.6f}" if denom else "NA",
                            "zero_of_12_origins": int(hist[0]),
                            "zero_fraction": f"{hist[0]/denom:.6f}" if denom else "NA",
                            "data_source": SRC,
                            "filter_rule": "t>=11; 12 historical hours t-11..t; partial means 1..11 observed, not an inclusion rule"})
        for h in HORIZONS:
            target = sub[:, h:]
            strict = counts[:, :-h] == 12
            all_origins = n * (N - h)
            history_capable = n * (N - 11 - h)
            obs_targets = int(target.sum())
            strict_history = int(strict.sum())
            both = int((strict & target).sum())
            target_rows.append({"policy": name, "horizon_hours": h, "candidate_station_count": n,
                                "all_temporal_station_origins": all_origins,
                                "observed_targets_all_origins": obs_targets,
                                "observed_target_fraction_all_origins": f"{obs_targets/all_origins:.6f}" if all_origins else "NA",
                                "history_capable_station_origins": history_capable,
                                "strict_12h_history_origins": strict_history,
                                "strict_history_and_observed_target": both,
                                "target_fraction_given_strict_history": f"{both/strict_history:.6f}" if strict_history else "NA",
                                "data_source": SRC,
                                "filter_rule": "t+h within 2022-2025; observed target mask only; strict input is t-11..t; no concentration values or imputation"})
    write_csv("input_window_availability.csv", window_rows)
    write_csv("input_window_count_distribution.csv", window_distribution)
    write_csv("horizon_target_availability.csv", target_rows)


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0088
    a1, a2 = math.radians(lat1), math.radians(lat2)
    da, db = a2 - a1, math.radians(lon2 - lon1)
    x = math.sin(da / 2) ** 2 + math.cos(a1) * math.cos(a2) * math.sin(db / 2) ** 2
    return 2 * r * math.asin(math.sqrt(x))


def spatial(meta, tiers, policies):
    n = len(meta)
    d = np.zeros((n, n), dtype=float)
    pairs = []
    for i in range(n):
        for j in range(i + 1, n):
            value = haversine_km(float(meta[i]["latitude"]), float(meta[i]["longitude"]),
                                 float(meta[j]["latitude"]), float(meta[j]["longitude"]))
            d[i, j] = d[j, i] = value
            pairs.append({"site_code_1": meta[i]["site_code"], "site_code_2": meta[j]["site_code"],
                          "great_circle_km": f"{value:.4f}", "data_source": "L0 station_eligibility.csv coordinates",
                          "filter_rule": "unordered distinct pairs among 35 L0 coverage candidates; haversine sphere radius 6371.0088 km"})
    write_csv("spatial_pairwise_distances.csv", pairs)
    lines = ["# Spatial feasibility — descriptive only", "",
             "Coordinates come from `../gate_l0/station_eligibility.csv`; tiers from `measurement_evidence_register.csv`. Great-circle distances use a 6371.0088 km sphere. No final holdout is selected.", "",
             "| Candidate set | Stations | Pairwise min / median / p90 / max (km) | Nearest-neighbor median / max (km) | Site types |",
             "|---|---:|---|---|---|"]
    for name in ("all35_R_plus_P", "R_qualifying31_R_only", "tier_A_R_only", "tier_A_plus_B_R_plus_P", "tier_A_plus_B_R_qualifying"):
        select, _ = policies[name]
        idx = np.flatnonzero(select)
        if len(idx) < 2:
            pair_text = nn_text = "NA"
        else:
            sub = d[np.ix_(idx, idx)]
            p = sub[np.triu_indices(len(idx), 1)]
            nn = np.min(sub + np.eye(len(idx)) * 1e6, axis=1)
            pair_text = " / ".join(f"{x:.2f}" for x in (np.min(p), np.median(p), np.percentile(p, 90), np.max(p)))
            nn_text = f"{np.median(nn):.2f} / {np.max(nn):.2f}"
        types = Counter(meta[i]["site_type"] for i in idx)
        lines.append(f"| {name} | {len(idx)} | {pair_text} | {nn_text} | " + ", ".join(f"{k} {v}" for k, v in sorted(types.items())) + " |")
    lines += ["", "## All 35 coordinates and nearest neighbors", "",
              "| Site | Tier | Local authority | Type | Latitude | Longitude | Nearest candidate | Distance (km) |",
              "|---|---|---|---|---:|---:|---|---:|"]
    for i, site in enumerate(meta):
        j = int(np.argmin(d[i] + np.where(np.arange(n) == i, 1e6, 0)))
        lines.append(f"| {site['site_code']} | {tiers[i]} | {site['local_authority']} | {site['site_type']} | {site['latitude']} | {site['longitude']} | {meta[j]['site_code']} | {d[i,j]:.2f} |")
    lines += ["", "## Interpretation", "",
              "The API authority labels span 14 names; Southwark contributes six stations, while several labels contribute one. CW3 is named `Tower Hamlets - Jubilee Park` in the LAQN site record but its API local-authority field says `Hackney`; authority summaries therefore use the supplied field and this mismatch needs provider confirmation. Site types are mixed, with roadside stations predominating. Among Tier A+B under R+P, BT4's nearest other Tier A+B site is 9.99 km away; BT4 falls below the R-only two-year screen. Among the 25 Tier A+B R-qualified sites, BY7 is farthest from its nearest peer at 5.85 km. These are descriptive isolation flags, not inclusion cutoffs. Pairwise and nearest-neighbor distances quantify clustering but do not establish independence of any selected station: future spatial holdouts need a supervisor-approved protocol and checks against duplicate/replacement sites. The ratified-only and Tier A+B rows show how spatial support contracts under measurement policy. The Tier A set is empty because no full dated model/equivalence history has yet been recovered.", ""]
    (OUT / "spatial_feasibility.md").write_text("\n".join(lines))


def self_test():
    x = np.array([[0] + [1] * 12 + [0] + [1] * 12], dtype=bool)
    c = rolling12_counts(x)
    assert c[0, 12] == c[0, 25] == 12 and c[0, 13] == 11
    assert np.count_nonzero(c == 12) == 2
    assert abs(haversine_km(51.5, -0.1, 51.5, -0.1)) < 1e-10
    assert 110 < haversine_km(51.0, 0.0, 52.0, 0.0) < 112
    assert canonical_family("FDAS") == canonical_family("FIDAS")
    print("L0C mask, window, distance and family tests passed")


def main():
    self_test()
    meta = read_metadata()
    status, negatives, extras = read_masks(meta)
    tiers, coverage = station_tables(meta, status, negatives)
    policies = masks_for_policies(status, negatives, tiers)
    policy_tables(status, negatives, tiers, policies)
    concurrency_tables(policies)
    window_and_target_tables(policies)
    spatial(meta, tiers, policies)
    print("counts", Counter(tiers), "R-qualified", sum(r["ratified_only_coverage_pass"] == "YES" for r in coverage),
          "R", int(np.count_nonzero(status == 1)), "P", int(np.count_nonzero(status == 2)),
          "negative R", int(np.count_nonzero(negatives == 1)), "CSV next-year endpoints", extras["endpoint_next_year"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("report", "self-test"))
    args = parser.parse_args()
    self_test() if args.action == "self-test" else main()
