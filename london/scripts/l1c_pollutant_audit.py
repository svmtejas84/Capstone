#!/usr/bin/env python3
"""Build L1C source-code timing register from committed inventory; no observations read."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/l1a/pollutant_inventory.csv"
DEST = ROOT / "results/l1c/pollutant_availability_audit.csv"
LAQN_HELP = "https://www.londonair.org.uk/london/asp/datasite.asp?info=help"
LAQN_RATI = "https://www.londonair.org.uk/london/asp/datasite.asp?info=rati"


def run():
    with SOURCE.open(newline="") as f:
        items = list(csv.DictReader(f))
    rows = []
    for item in items:
        code = item["source_species_code"]
        rows.append({
            "source_species_code": code,
            "scientific_name": item["scientific_name"],
            "original_unit": item["original_returned_unit"],
            "observation_interval": "hourly LAQN label [timestamp,timestamp+1h) in UTC/GMT",
            "qa_status_in_archive": "R_count=" + item["ratified_observations"] +
                                    "; P_count=" + str(int(item["observations_2016_2025"])-int(item["ratified_observations"])),
            "known_reporting_latency": "hourly bulletin automatic checks; no per-row publication timestamp or guaranteed delay found",
            "historical_publication_evidence": "none for exact archived value/version at each forecast origin",
            "revision_risk": "P may change; R finalized months later (usually 6-12 months); exact revision history absent",
            "operational_availability_classification": "RETROSPECTIVE ONLY for archived finalized values; contemporaneous version UNKNOWN",
            "earliest_permissible_input_time": "UNKNOWN for exact archived value; requires interval end and first publication of that version <= origin",
            "evidence_reference": f"london/results/l1a/pollutant_inventory.csv; london/results/historical_acquisition/acquisition_manifest.csv; {LAQN_HELP}; {LAQN_RATI}",
            "unresolved_issue": ("No numeric R hours; method concern also applies; " if code in {"PM1m", "TSPm", "DUSTm"} else "") +
                                "obtain historical preliminary snapshots and first-published/revision timestamps or provider version ledger",
            "data_source": "L1A pollutant_inventory.csv plus official LAQN help/ratification documentation; 2016-2025 archive",
            "filter_rule": "all 12 numeric source species codes; original units and QA preserved; no values or models used",
        })
    DEST.parent.mkdir(parents=True, exist_ok=True)
    with DEST.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    print(f"wrote {len(rows)} source-code rows to {DEST}")


if __name__ == "__main__":
    run()
