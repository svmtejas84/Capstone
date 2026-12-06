#!/usr/bin/env python3
"""Restartable London L0 LAQN observation inventory. Never mutates saved raw responses."""
import argparse
import csv
import hashlib
import json
import math
import os
import platform
import re
import sys
import time
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from pathlib import Path
from threading import Lock

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "laqn"
OUT = ROOT / "results" / "gate_l0"
RUN_LOG = ROOT / "logs" / "runs" / "l0_fetch.jsonl"
LOG_LOCK = Lock()
BASE = "https://api.erg.ic.ac.uk/AirQuality"
META_URL = BASE + "/Information/MonitoringSiteSpecies/GroupName=London/Json"
YEARS = range(2022, 2026)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def log_fetch(url, path, status):
    RUN_LOG.parent.mkdir(parents=True, exist_ok=True)
    item = {"utc": datetime.utcnow().isoformat() + "Z", "url": url, "path": str(path.relative_to(ROOT)), "status": status}
    with LOG_LOCK:
        with RUN_LOG.open("a") as f:
            f.write(json.dumps(item) + "\n")


def get_once(url, path, validate_json=True):
    if path.exists():
        log_fetch(url, path, "cached")
        return "cached"
    err = None
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=90, headers={"User-Agent": "ST-PIGNN-London-L0/1.0 (research inventory)"})
            r.raise_for_status()
            if validate_json:
                payload = json.loads(r.content)
                if path.name == "site_species.json" and "Sites" not in payload:
                    raise ValueError("unexpected metadata JSON")
                if path.name != "site_species.json" and "RawAQData" not in payload:
                    raise ValueError("unexpected observation JSON")
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=path.name + ".", suffix=".part", delete=False) as f:
                f.write(r.content)
                tmp_name = f.name
            already_saved = False
            try:
                os.link(tmp_name, path)  # atomic, never replaces an existing raw response
            except FileExistsError:
                already_saved = True
            finally:
                os.unlink(tmp_name)
            if already_saved:
                log_fetch(url, path, "cached after concurrent request")
                return "cached"
            log_fetch(url, path, "downloaded HTTP 200")
            return "downloaded"
        except Exception as e:
            err = str(e)
            time.sleep(1 + attempt * 2)
    result = "FAILED " + str(err)
    log_fetch(url, path, result)
    return result


def species(site):
    s = site.get("Species", [])
    return s if isinstance(s, list) else [s]


def sites():
    meta = json.loads((RAW / "site_species.json").read_bytes())
    return [s for s in meta["Sites"]["Site"] if any(x.get("@SpeciesCode") == "PM25" for x in species(s))]


def operating_in_year(site, year):
    item = next(x for x in species(site) if x.get("@SpeciesCode") == "PM25")
    begin = item.get("@DateMeasurementStarted", "")[:10]
    end = item.get("@DateMeasurementFinished", "")[:10]
    return (not begin or begin < f"{year+1}-01-01") and (not end or end >= f"{year}-01-01")


def url_for(code, year):
    return f"{BASE}/Data/SiteSpecies/SiteCode={code}/SpeciesCode=PM25/StartDate={year}-01-01/EndDate={year+1}-01-01/Json"


def fetch(workers):
    print("metadata", get_once(META_URL, RAW / "site_species.json"), flush=True)
    tasks = [(s["@SiteCode"], y) for s in sites() for y in YEARS if operating_in_year(s, y)]
    print(f"PM25 sites={len(sites())} site-years={len(tasks)}", flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(get_once, url_for(c, y), RAW / f"{c}_{y}.json"): (c, y) for c, y in tasks}
        for i, fut in enumerate(as_completed(futs), 1):
            c, y = futs[fut]
            result = fut.result()
            if result.startswith("FAILED") or i % 20 == 0 or i == len(tasks):
                print(i, len(tasks), c, y, result, flush=True)


def detail_url(code):
    return f"https://www.londonair.org.uk/london/asp/publicdetails.asp?site={code}"


def fetch_details(workers):
    tasks = [(s["@SiteCode"], detail_url(s["@SiteCode"])) for s in sites()]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(get_once, url, RAW / "site_details" / f"{code}.html", False): code for code, url in tasks}
        for i, fut in enumerate(as_completed(futs), 1):
            result = fut.result()
            if result.startswith("FAILED") or i % 20 == 0 or i == len(tasks):
                print(i, len(tasks), futs[fut], result, flush=True)


def records(path):
    obj = json.loads(path.read_bytes()).get("RawAQData", {})
    entries = obj.get("Data", [])
    if isinstance(entries, dict):
        entries = [entries]
    return entries or []


def rows_and_manifest():
    manifest = []
    for path in sorted(RAW.glob("*.json")):
        data = path.read_bytes()
        if path.name == "site_species.json":
            url = META_URL
        else:
            code, yr = path.stem.rsplit("_", 1)
            url = url_for(code, int(yr))
        manifest.append(dict(path=str(path.relative_to(ROOT)), url=url, sha256=sha(data), bytes=len(data), retrieved_utc=datetime.utcfromtimestamp(path.stat().st_mtime).isoformat() + "Z"))
    for path in sorted((RAW / "site_details").glob("*.html")):
        data = path.read_bytes()
        manifest.append(dict(path=str(path.relative_to(ROOT)), url=detail_url(path.stem), sha256=sha(data), bytes=len(data), retrieved_utc=datetime.utcfromtimestamp(path.stat().st_mtime).isoformat() + "Z"))
    out = []
    for s in sites():
        code = s["@SiteCode"]
        base = {"site_code": code, "site_name": s.get("@SiteName", ""), "site_type": s.get("@SiteType", ""),
                "local_authority": s.get("@LocalAuthorityName", ""), "data_manager": s.get("@DataManager", ""),
                "latitude": s.get("@Latitude", ""), "longitude": s.get("@Longitude", ""),
                "instrument_method": "UNKNOWN", "quality_flag_status": "UNKNOWN"}
        pm = next(x for x in species(s) if x.get("@SpeciesCode") == "PM25")
        base["pm25_measurement_started"] = pm.get("@DateMeasurementStarted", "")
        base["pm25_measurement_finished"] = pm.get("@DateMeasurementFinished", "")
        counts = []
        numeric_counts = []
        site_seen = []
        missing = False
        for y in YEARS:
            path = RAW / f"{code}_{y}.json"
            if not operating_in_year(s, y):
                counts.append(0)
                numeric_counts.append(0)
                out.append({**base, "year": y, "download_status": "OUTSIDE_METADATA_PERIOD", "observed_valid_hours": 0,
                            "finite_numeric_hours": 0, "timestamped_rows": 0, "missing_hours": "", "missing_fraction": "", "negative_values": 0,
                            "duplicate_timestamps": 0, "longest_missing_run_hours": "", "longest_internal_gap_hours": ""})
                continue
            if not path.exists():
                out.append({**base, "year": y, "download_status": "MISSING", "observed_valid_hours": "",
                            "finite_numeric_hours": "", "timestamped_rows": "", "missing_hours": "", "missing_fraction": "", "negative_values": "", "duplicate_timestamps": "", "longest_missing_run_hours": "", "longest_internal_gap_hours": ""})
                missing = True
                continue
            seen, numeric_seen, dup, neg = set(), set(), 0, 0
            for rec in records(path):
                stamp = rec.get("@MeasurementDateGMT", "")
                try:
                    dt = datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S")
                    val = float(rec.get("@Value", "nan"))
                except (TypeError, ValueError):
                    continue
                if dt.year != y or not math.isfinite(val):
                    continue
                numeric_seen.add(dt)
                if val < 0:
                    neg += 1
                    continue
                if dt in seen:
                    dup += 1
                seen.add(dt)
            hours = int((datetime(y + 1, 1, 1) - datetime(y, 1, 1)).total_seconds() / 3600)
            all_hours = sorted(seen)
            site_seen.extend(all_hours)
            longest = 0
            prev = datetime(y, 1, 1) - timedelta(hours=1)
            for dt in all_hours + [datetime(y + 1, 1, 1)]:
                longest = max(longest, int((dt - prev).total_seconds() / 3600) - 1)
                prev = dt
            counts.append(len(seen))
            numeric_counts.append(len(numeric_seen))
            internal = max((int((b - a).total_seconds() / 3600) - 1 for a, b in zip(all_hours, all_hours[1:])), default=0)
            out.append({**base, "year": y, "download_status": "OK", "observed_valid_hours": len(seen),
                        "finite_numeric_hours": len(numeric_seen), "timestamped_rows": len(records(path)), "missing_hours": hours - len(seen),
                        "missing_fraction": f"{(hours - len(seen)) / hours:.6f}", "negative_values": neg,
                        "duplicate_timestamps": dup, "longest_missing_run_hours": longest, "longest_internal_gap_hours": internal})
        total = sum(counts) if not missing else None
        numeric_total = sum(numeric_counts) if not missing else None
        site_seen.sort()
        internal_full = max((int((b - a).total_seconds() / 3600) - 1 for a, b in zip(site_seen, site_seen[1:])), default=0)
        for row in out[-4:]:
            row["four_year_observed_hours"] = total if total is not None else ""
            row["four_year_finite_numeric_hours"] = numeric_total if numeric_total is not None else ""
            row["max_internal_gap_2022_2025"] = internal_full if total is not None else ""
            row["two_year_hour_coverage_candidate"] = "YES" if total is not None and total >= 17520 else ("NO" if total is not None else "UNKNOWN")
            row["eligible"] = "UNKNOWN" if row["two_year_hour_coverage_candidate"] == "YES" else row["two_year_hour_coverage_candidate"]
    return out, manifest


def detail_rows():
    out = []
    for s in sites():
        code = s["@SiteCode"]
        path = RAW / "site_details" / f"{code}.html"
        if not path.exists():
            out.append(dict(site_code=code, detail_status="MISSING", qaqc="UNKNOWN", pm25_current_method="UNKNOWN", pm25_nonreference_mentioned="UNKNOWN", detail_url=detail_url(code)))
            continue
        page = BeautifulSoup(path.read_bytes(), "html.parser").get_text(" ", strip=True)
        detail = page.split("Species Monitored:", 1)[-1].split("Follow Us", 1)[0]
        qaqc = re.search(r"QA/QC:\s*([^:]+?)\s+Monitoring Dates:", page)
        methods = sorted(set(re.findall(r"PM2\.5 Particulate\s*\(by\s*([^)]*)\)", detail, flags=re.I)))
        out.append(dict(site_code=code, detail_status="OK", qaqc=qaqc.group(1).strip() if qaqc else "UNKNOWN",
                        pm25_current_method=";".join(m for m in methods if m) or "UNKNOWN",
                        pm25_nonreference_mentioned="YES" if "PM2.5 (not reference equiv.)" in detail else "NO",
                        detail_url=detail_url(code)))
    return out


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def report():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, manifest = rows_and_manifest()
    write_csv(OUT / "station_year_inventory.csv", rows)
    write_csv(OUT / "source_manifest.csv", manifest)
    details = detail_rows()
    write_csv(OUT / "site_details_inventory.csv", details)
    detail_by_code = {d["site_code"]: d for d in details}
    by_code = {}
    for row in rows:
        by_code.setdefault(row["site_code"], []).append(row)
    station_rows = []
    for code, yearly in sorted(by_code.items()):
        first = yearly[0]
        detail = detail_by_code[code]
        total = first["four_year_observed_hours"]
        coverage = first["two_year_hour_coverage_candidate"]
        station_rows.append({"site_code": code, "site_name": first["site_name"], "site_type": first["site_type"],
                             "local_authority": first["local_authority"], "latitude": first["latitude"], "longitude": first["longitude"],
                             "pm25_measurement_started": first["pm25_measurement_started"], "pm25_measurement_finished": first["pm25_measurement_finished"],
                             "hours_2022": yearly[0]["observed_valid_hours"], "hours_2023": yearly[1]["observed_valid_hours"],
                             "hours_2024": yearly[2]["observed_valid_hours"], "hours_2025": yearly[3]["observed_valid_hours"],
                             "four_year_observed_hours": total, "max_within_year_gap_hours": max((r["longest_missing_run_hours"] for r in yearly if isinstance(r["longest_missing_run_hours"], int)), default=""),
                             "four_year_finite_numeric_hours": first["four_year_finite_numeric_hours"],
                             "max_internal_gap_2022_2025": first["max_internal_gap_2022_2025"],
                             "two_year_hour_coverage_candidate": coverage, "qaqc": detail["qaqc"],
                             "current_page_pm25_method": detail["pm25_current_method"], "historical_method_verified": "NO",
                             "per_hour_quality_flags_verified": "NO", "eligible": "UNKNOWN" if coverage == "YES" else coverage,
                             "site_detail_url": detail["detail_url"]})
    write_csv(OUT / "station_eligibility.csv", station_rows)
    sites_done = {r["site_code"] for r in rows if r["year"] == 2025 and r["four_year_observed_hours"] != ""}
    candidates = {r["site_code"] for r in rows if r["year"] == 2025 and r["two_year_hour_coverage_candidate"] == "YES"}
    summary = {"metadata_sites_pm25": len(sites()), "site_years_downloaded": sum(r["download_status"] == "OK" for r in rows),
               "site_years_required": sum(operating_in_year(s, y) for s in sites() for y in YEARS),
               "sites_complete": len(sites_done), "two_year_hour_coverage_candidates": len(candidates),
               "verified_eligible": None, "candidate_site_types": dict(Counter(r["site_type"] for r in rows if r["year"] == 2025 and r["site_code"] in candidates)),
               "python": platform.python_version(), "requests": requests.__version__, "beautifulsoup4": __import__("bs4").__version__, "source": META_URL}
    (OUT / "inventory_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["fetch", "fetch-details", "report"])
    p.add_argument("--workers", type=int, default=4)
    a = p.parse_args()
    if a.action == "fetch":
        fetch(a.workers)
    elif a.action == "fetch-details":
        fetch_details(a.workers)
    else:
        report()
