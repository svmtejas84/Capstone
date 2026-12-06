#!/usr/bin/env python3
"""Separate complete-month 2026 LAQN partial-year extract; excluded from ten-year totals."""
import argparse
import csv
import hashlib
import json
import os
import tempfile
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import requests

from historical_archive import ROOT, OUT, RAW, HEADER, MET_CODES, request_url, response_complete_last, write_csv, read_csv

END = "2026-11-01T00:00:00Z"  # last complete month before session date 2026-11-18
LAST = "31/10/2026 23:00"
MANIFEST = OUT / "partial_2026_manifest.csv"
LOG = ROOT / "logs" / "runs" / "historical_2026.jsonl"


def plan():
    sites = json.loads((ROOT / "data/raw/laqn/site_species.json").read_bytes())["Sites"]["Site"]
    active = {x["@SiteCode"] for x in sites if (not x.get("@DateOpened") or x["@DateOpened"][:10] < "2026-11-01")
              and (not x.get("@DateClosed") or x["@DateClosed"][:10] >= "2026-01-01")}
    forms = read_csv(OUT / "station_species_form_inventory.csv")
    by_site = defaultdict(list)
    for row in forms:
        if row["site_code"] in active and row["source_species_code"] not in MET_CODES:
            by_site[row["site_code"]].append(row["source_species_code"])
    assert active <= set(by_site), f"active sites without pollutant form: {active-set(by_site)}"
    rows = []
    for site, species in sorted(by_site.items()):
        for i, offset in enumerate(range(0, len(species), 6), 1):
            batch = species[offset:offset+6]
            request_id = f"{site}_2026_Jan_Oct_batch{i:02d}"
            path = RAW / "partial_2026" / (request_id + ".csv")
            data = path.read_bytes() if path.exists() else None
            valid = bool(data and response_complete_last(data, LAST))
            rows.append({"request_id": request_id, "site_code": site, "start_utc": "2026-01-01T00:00:00Z",
                         "end_utc_exclusive": END, "selected_source_species_codes": "|".join(batch),
                         "temporal_resolution": "hourly", "url": request_url(site, batch, 2026, 2026).replace("end=1-jan-2026", "end=1-nov-2026"),
                         "local_path": str(path.relative_to(ROOT)), "status": "SAVED" if valid else "INVALID_CACHED" if data else "PLANNED",
                         "bytes": len(data) if data else "", "sha256": hashlib.sha256(data).hexdigest() if data else "",
                         "retrieved_utc": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat() if data else "",
                         "source_rule": "2026-01-01 to 2026-11-01 exclusive; complete months only; separate from 2016-2025 totals"})
    write_csv(MANIFEST, rows)
    print("2026 partial planned", len(rows), "requests", len(active), "active sites", flush=True)


def one(row):
    path = ROOT / row["local_path"]
    if path.exists():
        return row["request_id"], "CACHED" if response_complete_last(path.read_bytes(), LAST) else "INVALID_CACHED", path.stat().st_size
    error = ""
    for attempt in range(3):
        try:
            r = requests.get(row["url"], timeout=180, headers={"User-Agent": "ST-PIGNN-London-L1-DATA/1.0 academic historical archive"})
            r.raise_for_status()
            data = r.content
            if not response_complete_last(data, LAST):
                raise ValueError(f"incomplete 2026 CSV {len(data)} bytes")
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=path.name + ".", suffix=".part", delete=False) as f:
                f.write(data)
                temp = f.name
            try:
                os.link(temp, path)
            except FileExistsError:
                pass
            finally:
                os.unlink(temp)
            return row["request_id"], "DOWNLOADED", len(data)
        except Exception as exc:
            error = repr(exc)
            time.sleep(2 ** attempt)
    return row["request_id"], "FAILED " + error, 0


def fetch(workers):
    rows = [r for r in read_csv(MANIFEST) if r["status"] == "PLANNED"]
    LOG.parent.mkdir(parents=True, exist_ok=True)
    print("2026 partial fetching", len(rows), "requests", flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(one, r) for r in rows]
        for n, future in enumerate(as_completed(futures), 1):
            rid, status, size = future.result()
            with LOG.open("a") as f:
                f.write(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "request_id": rid, "status": status, "bytes": size}) + "\n")
            if n % 10 == 0 or status.startswith("FAILED") or n == len(rows):
                print("2026 partial", n, len(rows), rid, status, flush=True)
    plan()


def report():
    rows = []
    for item in read_csv(MANIFEST):
        if item["status"] != "SAVED":
            continue
        path = ROOT / item["local_path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError(f"hash mismatch {path}")
        labels = []
        counts = Counter()
        qa = Counter()
        with path.open(newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != HEADER.split(","):
                raise ValueError(f"bad CSV header {path}")
            for r in reader:
                if r["Species"] not in labels:
                    labels.append(r["Species"])
                if r["Value"].strip():
                    float(r["Value"])
                    counts[r["Species"]] += 1
                    qa[(r["Species"], r["Provisional or Ratified"])] += 1
        codes = item["selected_source_species_codes"].split("|")
        if len(labels) != len(codes):
            raise ValueError(f"species mismatch {path}")
        for label, code in zip(labels, codes):
            rows.append({"site_code": item["site_code"], "source_species_code": code, "source_species_label": label,
                         "year": 2026, "through_utc_exclusive": END, "observed_rows": counts[label],
                         "ratified_observed_rows": qa[(label, "R")], "provisional_observed_rows": qa[(label, "P")],
                         "unknown_quality_observed_rows": counts[label]-qa[(label, "R")]-qa[(label, "P")],
                         "data_source": item["local_path"], "filter_rule": "finite numeric Value, Jan-Oct 2026 only; separate from ten-year counts"})
    if rows:
        write_csv(OUT / "partial_2026_coverage.csv", rows)
    print("2026 partial source rows", len(rows), "observed values", sum(r["observed_rows"] for r in rows), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=("plan", "fetch", "report"))
    p.add_argument("--workers", type=int, default=3)
    a = p.parse_args()
    globals()[a.action](**({"workers": a.workers} if a.action == "fetch" else {}))
