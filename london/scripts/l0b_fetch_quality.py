#!/usr/bin/env python3
"""Fetch immutable LAQN hourly CSVs with published P/R quality field."""
import csv
import hashlib
import os
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "l0b_quality"
OUT = ROOT / "results" / "gate_l0b"
LOG = ROOT / "logs" / "runs" / "l0b_quality_download.log"
BASE = "https://www.londonair.org.uk/london/asp/downloadsite.asp"


def url_for(code, year):
    params = {"site": code, "species1": "PM25m", "species2": "", "species3": "", "species4": "",
              "species5": "", "species6": "", "start": f"1-jan-{year}", "end": f"1-jan-{year+1}",
              "res": "6", "period": "hourly", "units": "ugm3"}
    return BASE + "?" + urlencode(params)


def one(task):
    code, year = task
    path = RAW / f"{code}_{year}.csv"
    if path.exists():
        return task, "CACHED"
    url = url_for(code, year)
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=90, headers={"User-Agent": "ST-PIGNN-London-L0B/1.0 research quality audit"})
            r.raise_for_status()
            data = r.content
            if not data.startswith(b"Site,Species,ReadingDateTime,Value,Units,Provisional or Ratified"):
                raise ValueError(f"unexpected CSV response {len(data)} bytes")
            RAW.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="wb", dir=RAW, prefix=path.name + ".", suffix=".part", delete=False) as f:
                f.write(data)
                temp = f.name
            try:
                os.link(temp, path)
            except FileExistsError:
                pass
            finally:
                os.unlink(temp)
            return task, "DOWNLOADED"
        except Exception as e:
            error = repr(e)
            time.sleep(2 ** attempt)
    return task, "FAILED " + error


def main():
    with (ROOT / "results" / "gate_l0" / "station_eligibility.csv").open() as f:
        codes = [r["site_code"] for r in csv.DictReader(f) if r["two_year_hour_coverage_candidate"] == "YES"]
    assert len(codes) == len(set(codes)) == 35
    tasks = [(code, year) for code in codes for year in range(2022, 2026)]
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(one, task) for task in tasks]
        for future in as_completed(futures):
            (code, year), status = future.result()
            line = f"{datetime.now(timezone.utc).isoformat()} {code} {year} {status}"
            with LOG.open("a") as f:
                f.write(line + "\n")
            print(line, flush=True)
    rows = []
    for code, year in tasks:
        path = RAW / f"{code}_{year}.csv"
        data = path.read_bytes() if path.exists() else None
        rows.append({"site_code": code, "year": year, "url": url_for(code, year),
                     "status": "SAVED" if data else "MISSING", "sha256": hashlib.sha256(data).hexdigest() if data else "",
                     "bytes": len(data) if data else "",
                     "retrieved_utc": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat() if data else ""})
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "quality_csv_manifest.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("saved", sum(r["status"] == "SAVED" for r in rows), "of", len(rows))


if __name__ == "__main__":
    main()
