#!/usr/bin/env python3
"""Join frozen L0 candidates with historical method and published quality evidence."""
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
L0 = ROOT / "results" / "gate_l0"
OUT = ROOT / "results" / "gate_l0b"

# 2022 LAQN Summary Report, Table 8 (PDF page 19). These are annual report
# instrument-family labels, not model histories or effective dates.
METHOD_2022 = {
    "BL0": "FDMS", "BQ7": "FDAS", "BQ9": "FDAS", "BT4": "BAMH",
    "BX2": "FDAS", "BY7": "BAMH", "CE2": "FDAS", "CR8": "BAMH",
    "CW3": "FDAS", "GB0": "FDMS", "GN0": "FDMS", "GN3": "FDMS",
    "GN6": "FDMS", "GR9": "FDMS", "HP1": "FDAS", "LB4": "FDMS",
    "LW2": "FDMS", "LW5": "BAMH", "NM2": "BAMH", "NM3": "BAMH",
    "SK6": "FDAS", "SK8": "FDAS", "SK9": "FDAS", "SKA": "FDAS",
    "SKB": "FDAS", "SKC": "FDAS", "ST5": "BAMH", "TH4": "FDMS",
    "WMD": "BAMH",
}

# The AURN pages identify the same physical LAQN locations, not additional
# stations. Method shown is the site's present label, not a dated history.
AURN = {
    "BL0": ("CLL2", "UKA00211", "GB0566A", "FIDAS"),
    "BQ9": ("BEX", "UKA00238", "GB0608A", "FIDAS"),
    "CD1": ("CA1", "UKA00259", "GB0636A", "BAM"),
    "HP1": ("HP1", "UKA00656", "GB1098A", "FIDAS"),
}


def main():
    with (L0 / "station_eligibility.csv").open() as f:
        sites = [r for r in csv.DictReader(f) if r["two_year_hour_coverage_candidate"] == "YES"]
    assert len(sites) == len(set(r["site_code"] for r in sites)) == 35
    with (OUT / "quality_station_year.csv").open() as f:
        quality_years = list(csv.DictReader(f))
    quality = defaultdict(list)
    for row in quality_years:
        quality[row["site_code"]].append(row)
    rows = []
    for site in sites:
        code = site["site_code"]
        q = quality[code]
        assert len(q) == 4 and all(r["csv_file_status"] == "SAVED" for r in q)
        r_hours = sum(int(r["api_matched_ratified"]) for r in q)
        p_hours = sum(int(r["api_matched_provisional"]) for r in q)
        other = sum(int(r["api_matched_unknown_flag"]) for r in q)
        assert r_hours + p_hours + other == int(site["four_year_observed_hours"])
        method = METHOD_2022.get(code, "UNKNOWN")
        aurn = AURN.get(code)
        current_defra = aurn[3] if aurn else ""
        current_laqn = site["current_page_pm25_method"] or "UNKNOWN"
        issues = []
        if method != "UNKNOWN" and current_laqn not in (method, "UNKNOWN"):
            issues.append("2022_vs_current_LAQN_family_differs")
        if aurn and current_laqn != current_defra:
            issues.append("current_LAQN_vs_Defra_family_differs")
        if code == "BT8":
            issues.append("2022_report_FINE_TEOM_starred_non_equivalent_but_zero_PM25_hours")
        if code == "BQ9":
            issues.append("BX9_BQ9_reported_same_coordinates_only_BQ9_coverage_candidate")
        evidence = "laqn_2022_summary.pdf#table-8" if method != "UNKNOWN" else ""
        if aurn:
            evidence += (";" if evidence else "") + f"defra_site_{code}.html"
        rows.append({
            "site_code": code, "site_name": site["site_name"], "site_type": site["site_type"],
            "local_authority": site["local_authority"], "latitude": site["latitude"], "longitude": site["longitude"],
            "coverage_2022_2025_observed_nonnegative_hours": site["four_year_observed_hours"],
            "coverage_17520_status": "VERIFIED", "reported_2022_pm25_family": method,
            "reported_2022_pm25_family_evidence": evidence,
            "current_LAQN_page_family_not_historical": current_laqn,
            "current_LAQN_page_source_url": site["site_detail_url"],
            "current_Defra_page_family_not_historical": current_defra,
            "historical_manufacturer": "UNKNOWN", "historical_exact_model": "UNKNOWN",
            "historical_model_operating_dates": "UNKNOWN",
            "historical_fidas_method_11_status": "UNKNOWN" if method in ("FDAS", "UNKNOWN") or current_laqn == "FDAS" or current_defra == "FIDAS" else "NOT_APPLICABLE_TO_REPORTED_2022_FAMILY",
            "historical_correction_status_for_API_hours": "UNKNOWN",
            "published_2022_annual_fidas_correction": "DIVIDE_BY_1.06" if method == "FDAS" else "NOT_APPLICABLE_OR_UNKNOWN",
            "historical_instrument_eligibility": "UNKNOWN",
            "ratified_API_hours": r_hours, "provisional_API_hours": p_hours, "unknown_flag_API_hours": other,
            "quality_evidence_status": "ALL_API_HOURS_RATIFIED" if p_hours == other == 0 else "MIXED_RATIFIED_PROVISIONAL",
            "ratified_hours_17520_descriptive": "YES" if r_hours >= 17520 else "NO",
            "combined_verified_eligibility": "UNKNOWN", "potentially_eligible_pending_evidence": "YES",
            "defra_site_id": aurn[0] if aurn else "", "defra_uka_id": aurn[1] if aurn else "",
            "defra_eu_id": aurn[2] if aurn else "", "identity_notes": ";".join(issues),
            "quality_evidence_reference": "quality_csv_manifest.csv;quality_station_year.csv",
        })
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "station_eligibility_l0b.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("candidates", len(rows), "verified", sum(r["combined_verified_eligibility"] == "VERIFIED" for r in rows),
          "potential", sum(r["potentially_eligible_pending_evidence"] == "YES" for r in rows),
          "all-R stations", sum(r["quality_evidence_status"] == "ALL_API_HOURS_RATIFIED" for r in rows))


if __name__ == "__main__":
    main()
