#!/usr/bin/env python3
"""Inventory 2016-2025 LAQN stations and all manual-download species codes."""
import argparse
import csv
import hashlib
import json
import os
import re
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
META = ROOT / "data" / "raw" / "laqn" / "site_species.json"
RAW = ROOT / "data" / "raw" / "historical_laqn" / "forms"
OUT = ROOT / "results" / "historical_acquisition"
LOG = ROOT / "logs" / "runs" / "historical_forms.jsonl"


def overlapping_sites():
    sites = json.loads(META.read_bytes())["Sites"]["Site"]
    keep = []
    for site in sites:
        start = date.fromisoformat(site["@DateOpened"][:10]) if site.get("@DateOpened") else date(1900, 1, 1)
        end = date.fromisoformat(site["@DateClosed"][:10]) if site.get("@DateClosed") else date(2100, 1, 1)
        if start < date(2026, 1, 1) and end >= date(2016, 1, 1):
            keep.append(site)
    return keep


def url(code):
    return f"https://www.londonair.org.uk/london/asp/datasite.asp?site={code}"


def one(site):
    code = site["@SiteCode"]
    path = RAW / f"{code}.html"
    if path.exists():
        return code, "CACHED"
    error = ""
    for attempt in range(2):
        try:
            response = requests.get(url(code), timeout=45, headers={"User-Agent": "ST-PIGNN-London-L1-DATA/1.0 inventory"})
            response.raise_for_status()
            if b"CBXSpecies" not in response.content:
                raise ValueError("no species checkboxes in response")
            RAW.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="wb", dir=RAW, prefix=code + ".", suffix=".part", delete=False) as f:
                f.write(response.content)
                temp = f.name
            try:
                os.link(temp, path)
            except FileExistsError:
                pass
            finally:
                os.unlink(temp)
            return code, "DOWNLOADED"
        except Exception as exc:
            error = repr(exc)
            time.sleep(2 ** attempt)
    return code, "FAILED " + error


def fetch_forms(workers):
    sites = overlapping_sites()
    LOG.parent.mkdir(parents=True, exist_ok=True)
    print("site forms planned", len(sites), flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(one, site) for site in sites]
        for idx, future in enumerate(as_completed(futures), 1):
            code, status = future.result()
            with LOG.open("a") as f:
                f.write(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "site_code": code, "status": status}) + "\n")
            if idx % 10 == 0 or status.startswith("FAILED") or idx == len(futures):
                print(idx, len(futures), code, status, flush=True)


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def report():
    sites = overlapping_sites()
    rows = []
    forms = []
    for site in sites:
        code = site["@SiteCode"]
        path = RAW / f"{code}.html"
        if not path.exists():
            forms.append({"site_code": code, "url": url(code), "status": "MISSING", "sha256": "", "bytes": "", "retrieved_utc": ""})
            continue
        data = path.read_bytes()
        forms.append({"site_code": code, "url": url(code), "status": "SAVED", "sha256": hashlib.sha256(data).hexdigest(),
                      "bytes": len(data), "retrieved_utc": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat()})
        soup = BeautifulSoup(data, "html.parser")
        found = []
        for item in soup.find_all("input"):
            if not re.fullmatch(r"CBXSpecies\d+", item.get("name", ""), flags=re.I):
                continue
            species = item.get("value", "")
            if species:
                found.append((species, item.parent.get_text(" ", strip=True)))
        if not found:
            raise ValueError(f"no species codes in {path}")
        if len(found) != len({x[0] for x in found}):
            raise ValueError(f"duplicate species code in {path}")
        for species, label in found:
            rows.append({"site_code": code, "site_name": site.get("@SiteName", ""), "site_type": site.get("@SiteType", ""),
                         "local_authority": site.get("@LocalAuthorityName", ""), "latitude": site.get("@Latitude", ""),
                         "longitude": site.get("@Longitude", ""), "site_opened": site.get("@DateOpened", ""),
                         "site_closed": site.get("@DateClosed", ""), "source_species_code": species, "source_species_label": label,
                         "species_period_2016_2025": "UNKNOWN_UNLESS_SIX_API_SPECIES", "temporal_resolution": "HOURLY_OPTION_PRESENT_UNVERIFIED",
                         "data_source": str(path.relative_to(ROOT)), "filter_rule": "site operating period overlaps 2016-2025; CBXSpecies input on official LAQN site download page"})
    write_csv(OUT / "form_source_manifest.csv", forms)
    if rows:
        write_csv(OUT / "station_species_form_inventory.csv", rows)
    print("forms saved", sum(x["status"] == "SAVED" for x in forms), "of", len(forms),
          "site-species pairs", len(rows), "species codes", sorted({x["source_species_code"] for x in rows}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("fetch-forms", "report"))
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.action == "fetch-forms":
        fetch_forms(args.workers)
    else:
        report()
