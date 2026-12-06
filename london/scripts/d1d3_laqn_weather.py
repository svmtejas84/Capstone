#!/usr/bin/env python3
"""Bounded, immutable LAQN meteorology CSV acquisition and audit.

Only site-form-listed weather codes are requested. This source is a retrospective
archive; its final values are not certified operational inputs.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

import requests

ROOT = Path(__file__).resolve().parents[1]
FORM = ROOT / "results/historical_acquisition/station_species_form_inventory.csv"
OUT_DIR = ROOT / "results/data_engineering"
RAW = ROOT / "data/raw/meteorology/observations/laqn"
LOG = ROOT / "logs/runs/d1d3_laqn_weather.jsonl"
CODES = {"WSPD", "WDIR", "TMP", "RHUM", "BP", "RAIN", "SOLR"}
SAMPLE_SITES = {"BG1", "GR4", "TD0", "BQ7", "GB6", "HK6", "BX2"}
HEADER = ["Site", "Species", "ReadingDateTime", "Value", "Units", "Provisional or Ratified"]
BASE = "https://www.londonair.org.uk/london/asp/downloadsite.asp"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def requests_plan(mode):
    forms = defaultdict(set)
    with FORM.open(newline="") as f:
        for r in csv.DictReader(f):
            if r["source_species_code"] in CODES:
                forms[r["site_code"]].add(r["source_species_code"])
    if mode == "sample":
        windows = (("2022-01-01", "2022-01-08"), ("2023-07-01", "2023-07-08"))
        sites = sorted(forms.keys() & SAMPLE_SITES)
    elif mode == "screen":
        windows = (("2023-07-01", "2023-07-08"),)
        sites = sorted(forms)
    elif mode == "gapfill":
        # Three annual responses repeatedly reset their connections. Four
        # smaller source requests preserve the same UTC year without gaps.
        windows = ()
        sites = ["EA7", "GB6", "HR1"]
    else:
        windows = tuple((f"{y}-01-01", f"{y+1}-01-01") for y in range(2021, 2025))
        # All listed site/series are retained: a blank one-week screen cannot
        # establish that a different historical year had no observations.
        sites = sorted(forms)
    rows = []
    for site in sites:
        codes = sorted(forms[site])
        site_windows = windows
        if mode == "gapfill":
            year = {"EA7": 2024, "GB6": 2023, "HR1": 2021}[site]
            dates = (f"{year}-01-01", f"{year}-04-01", f"{year}-07-01", f"{year}-10-01", f"{year+1}-01-01")
            site_windows = tuple(zip(dates[:-1], dates[1:]))
        for start, end in site_windows:
            for batch_index in range(0, len(codes), 6):
                selected = codes[batch_index:batch_index+6]
                params = {"site": site, **{f"species{i}": selected[i-1] if i <= len(selected) else "" for i in range(1, 7)},
                          "start": datetime.fromisoformat(start).strftime("%-d-%b-%Y").lower(),
                          "end": datetime.fromisoformat(end).strftime("%-d-%b-%Y").lower(),
                          "res": "6", "period": "hourly", "units": "ugm3"}
                rid = f"{mode}_{site}_{start}_batch{batch_index//6+1:02d}"
                path = RAW / mode / (rid + ".csv")
                rows.append({"request_id": rid, "source": "LAQN manual hourly CSV weather; retrospective final export",
                             "site_code": site, "species_codes": "|".join(selected), "start_date_utc": start,
                             "end_date_utc_exclusive": end, "url": BASE + "?" + urlencode(params),
                             "local_path": str(path.relative_to(ROOT)), "status": "PLANNED", "bytes": "",
                             "sha256": "", "retrieved_utc": "", "csv_rows": "", "numeric_rows": "", "qa_R": "", "qa_P": "", "error": ""})
    return rows


def inspect(data, row):
    text = data.decode("utf-8-sig")
    if "Response object error" in text or "ASP" in text[-300:]:
        raise ValueError("provider buffer/error response")
    parsed = list(csv.DictReader(io.StringIO(text)))
    if not parsed or list(parsed[0]) != HEADER:
        raise ValueError("unexpected LAQN CSV schema")
    allowed = set(row["species_codes"].split("|"))
    expected_hours = (datetime.fromisoformat(row["end_date_utc_exclusive"]) - datetime.fromisoformat(row["start_date_utc"])).days * 24
    if len(parsed) != expected_hours * len(allowed):
        raise ValueError(f"incomplete CSV: {len(parsed)} rows, expected {expected_hours * len(allowed)}")
    seen = set()
    for p in parsed:
        if p["Site"] != row["site_code"] or p["Species"] not in allowed:
            raise ValueError("site/species mismatch")
        t = datetime.strptime(p["ReadingDateTime"], "%d/%m/%Y %H:%M").replace(tzinfo=timezone.utc)
        if not (row["start_date_utc"] <= t.date().isoformat() < row["end_date_utc_exclusive"]):
            raise ValueError("time outside requested window")
        key = (p["Species"], t)
        if key in seen:
            raise ValueError("duplicate species-hour")
        seen.add(key)
        if p["Value"]:
            float(p["Value"])
    numeric = [p for p in parsed if p["Value"]]
    return len(parsed), len(numeric), sum(p["Provisional or Ratified"] == "R" for p in numeric), sum(p["Provisional or Ratified"] == "P" for p in numeric)


def run(mode, fetch):
    rows = requests_plan(mode)
    out = OUT_DIR / f"laqn_weather_{mode}_manifest.csv"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prior = {}
    if out.exists():
        with out.open(newline="") as f:
            prior = {r["request_id"]: r for r in csv.DictReader(f)}
    RAW.mkdir(parents=True, exist_ok=True)
    total_bytes = 0
    for row in rows:
        path = ROOT / row["local_path"]
        if path.exists():
            data = path.read_bytes()
            old = prior.get(row["request_id"])
            if old and old["sha256"] and sha(data) != old["sha256"]:
                raise ValueError(f"cached source hash changed: {row['request_id']}")
            status = "CACHED"
        elif fetch:
            try:
                error = None
                for attempt in range(3):
                    try:
                        response = requests.get(row["url"], timeout=90, headers={"User-Agent": "ST-PIGNN-London-D1D3/1.0"})
                        response.raise_for_status()
                        data = response.content
                        inspect(data, row)
                        error = None
                        break
                    except (requests.RequestException, ValueError) as e:
                        error = e
                        if attempt < 2:
                            time.sleep(2 ** attempt)
                if error:
                    raise error
                if len(data) > 10_000_000:
                    raise ValueError("single-response 10 MB budget exceeded")
                if total_bytes + len(data) > 500_000_000:
                    raise ValueError("500 MB bounded-acquisition budget exceeded")
                path.parent.mkdir(parents=True, exist_ok=True)
                tmp = path.with_name(path.name + ".part")
                with tmp.open("wb") as f:
                    f.write(data); f.flush(); os.fsync(f.fileno())
                os.link(tmp, path)
                tmp.unlink()
                status = "SAVED"
                time.sleep(0.25)
            except Exception as e:
                row["status"] = "FAILED"
                row["error"] = repr(e)[:300]
                print("FAILED", row["request_id"], row["error"], flush=True)
                continue
        else:
            continue
        count, numeric, rat, prov = inspect(data, row)
        total_bytes += len(data)
        row.update(status=status, bytes=len(data), sha256=sha(data),
                   retrieved_utc=datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
                   csv_rows=count, numeric_rows=numeric, qa_R=rat, qa_P=prov)
        print(status, row["request_id"], len(data), numeric, flush=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "mode": mode,
                            "requests": len(rows), "status": dict(Counter(r["status"] for r in rows)),
                            "numeric_rows": sum(int(r["numeric_rows"] or 0) for r in rows)}) + "\n")
    print("summary", dict(Counter(r["status"] for r in rows)), "numeric", sum(int(r["numeric_rows"] or 0) for r in rows))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("sample", "screen", "core", "gapfill"))
    p.add_argument("--fetch", action="store_true")
    args = p.parse_args()
    run(args.mode, args.fetch)
