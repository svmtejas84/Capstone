#!/usr/bin/env python3
"""Plan, fetch, and audit LAQN manual hourly CSV archives without overwriting raw files.

Requests are site-wide and span the ten complete calendar years, so the number
of HTTP requests scales with site/species batches rather than site-years.
"""
import argparse
import csv
import hashlib
import json
import math
import os
import tempfile
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlencode

import requests
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "historical_acquisition"
RAW = ROOT / "data" / "raw" / "historical_laqn"
LOG = ROOT / "logs" / "runs" / "historical_archive.jsonl"
MANIFEST = OUT / "acquisition_manifest.csv"
BASE = "https://www.londonair.org.uk/london/asp/downloadsite.asp"
HEADER = "Site,Species,ReadingDateTime,Value,Units,Provisional or Ratified"
MET_CODES = {"WSPD", "WDIR", "BP", "TMP", "RAIN", "SOLR", "RHUM"}
SOURCE_TO_LABEL = {"NOm": "NO", "NO2m": "NO2", "NOXm": "NOX", "O3m": "O3",
                   "PM10m": "PM10", "PM25m": "PM2.5", "PM1m": "PM1", "FINE": "FINE",
                   "TSPm": "TSP", "COm": "CO", "SO2m": "SO2", "DUSTm": "DUST",
                   "BENZm": "BENZ"}


def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields or list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def request_url(site, species, year_start=2016, year_end=2026):
    params = {"site": site}
    params.update({f"species{i}": species[i-1] if i <= len(species) else "" for i in range(1, 7)})
    params.update(start=f"1-jan-{year_start}", end=f"1-jan-{year_end}", res="6", period="hourly", units="ugm3")
    return BASE + "?" + urlencode(params)


def response_complete(data, end_year):
    """Reject ASP error pages that begin with a genuine CSV header."""
    return response_complete_last(data, f"31/12/{end_year-1} 23:00")


def response_complete_last(data, last_stamp):
    if not data.startswith((HEADER + "\r\n").encode()) or b"Response Buffer to exceed" in data:
        return False
    lines = data.splitlines()
    if len(lines) < 2 or len(lines[-1].split(b",")) != 6:
        return False
    return lines[-1].split(b",")[2] == last_stamp.encode()


def parse_laqn_hour(source_text):
    # The official ERG API documentation says Data DateTime is always GMT;
    # L0B matched manual CSV hours to that API's hour axis.
    return datetime.strptime(source_text, "%d/%m/%Y %H:%M").replace(tzinfo=timezone.utc)


def plan():
    inventory = read_csv(OUT / "station_species_form_inventory.csv")
    assert inventory, "run historical_inventory.py report first"
    by_site = defaultdict(list)
    years = {}
    for row in inventory:
        code = row["source_species_code"]
        site = row["site_code"]
        first = max(2016, int(row["site_opened"][:4]) if row["site_opened"] else 2016)
        last_exclusive = min(2026, (int(row["site_closed"][:4]) + 1) if row["site_closed"] else 2026)
        years[site] = (first, last_exclusive)
        if code not in MET_CODES:
            by_site[site].append(code)
    rows = []
    rejected = []
    for site, species in sorted(by_site.items()):
        assert len(species) == len(set(species))
        for batch_no, offset in enumerate(range(0, len(species), 6), 1):
            batch = species[offset:offset+6]
            first, end = years[site]
            long_id = f"{site}_{first}_{end-1}_batch{batch_no:02d}"
            long_path = RAW / "archive_2016_2025" / (long_id + ".csv")
            long_data = long_path.read_bytes() if long_path.exists() else None
            if long_data and not response_complete(long_data, end):
                rejected.append({"request_id": long_id, "local_path": str(long_path.relative_to(ROOT)),
                                 "bytes": len(long_data), "sha256": hashlib.sha256(long_data).hexdigest(),
                                 "reason": "ASP_BUFFER_LIMIT_OR_TRUNCATION; preserved, excluded from source counts"})
            spans = [(first, end, long_path)] if long_data and response_complete(long_data, end) else [
                (y, min(y+3, end), None) for y in range(first, end, 3)]
            for lo, hi, existing in spans:
                request_id = long_id if existing else f"{site}_{lo}_{hi-1}_batch{batch_no:02d}"
                path = existing or RAW / "archive_partitions" / (request_id + ".csv")
                data = path.read_bytes() if path.exists() else None
                complete = bool(data and response_complete(data, hi))
                if data and not complete:
                    rejected.append({"request_id": request_id, "local_path": str(path.relative_to(ROOT)),
                                     "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                                     "reason": "ASP_BUFFER_LIMIT_OR_TRUNCATION; preserved, excluded from source counts"})
                rows.append({"request_id": request_id, "site_code": site, "start_utc": f"{lo}-01-01T00:00:00Z",
                             "end_utc_exclusive": f"{hi}-01-01T00:00:00Z", "temporal_resolution": "hourly",
                             "selected_source_species_codes": "|".join(batch), "url": request_url(site, batch, lo, hi),
                             "local_path": str(path.relative_to(ROOT)), "status": "SAVED" if complete else "INVALID_CACHED" if data else "PLANNED",
                             "bytes": len(data) if data else "", "sha256": hashlib.sha256(data).hexdigest() if data else "",
                             "retrieved_utc": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat() if data else "",
                             "source_rule": "official LAQN site form; complete pre-existing long response reused" if existing else
                             "official LAQN site form; at most three calendar years within site operating dates"})
    write_csv(MANIFEST, rows)
    if rejected:
        write_csv(OUT / "rejected_response_manifest.csv", rejected)
    print("planned", len(rows), "bounded requests", len(by_site), "sites", len({s for r in rows for s in r["selected_source_species_codes"].split("|")}), "codes", "rejected", len(rejected), flush=True)


def one(row):
    path = ROOT / row["local_path"]
    if path.exists():
        if not response_complete(path.read_bytes(), int(row["end_utc_exclusive"][:4])):
            return row["request_id"], "INVALID_CACHED", path.stat().st_size
        if row["sha256"] and hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError(f"existing raw hash changed: {path}")
        return row["request_id"], "CACHED", path.stat().st_size
    error = ""
    for attempt in range(3):
        try:
            response = requests.get(row["url"], timeout=240, headers={"User-Agent": "ST-PIGNN-London-L1-DATA/1.0 academic historical archive"})
            response.raise_for_status()
            data = response.content
            if not response_complete(data, int(row["end_utc_exclusive"][:4])):
                raise ValueError(f"unexpected LAQN CSV response ({len(data)} bytes)")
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


def fetch(workers, limit):
    if not MANIFEST.exists():
        raise FileNotFoundError("run plan before fetch")
    rows = read_csv(MANIFEST)
    todo = [r for r in rows if r["status"] == "PLANNED"]
    if limit:
        todo = todo[:limit]
    LOG.parent.mkdir(parents=True, exist_ok=True)
    print("fetching", len(todo), "of", len(rows), "with", workers, "workers", flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(one, row) for row in todo]
        for idx, future in enumerate(as_completed(futures), 1):
            request_id, status, n = future.result()
            with LOG.open("a") as f:
                f.write(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "request_id": request_id,
                                    "status": status, "bytes": n}) + "\n")
            if idx % 5 == 0 or idx == len(futures) or status.startswith("FAILED"):
                print(idx, len(futures), request_id, status, n, flush=True)
    plan()


def audit():
    """Vectorized per-file audit; memory stays bounded to one response file."""
    rows = read_csv(MANIFEST)
    out, monthly_out, invalid = [], [], []
    for index, item in enumerate(rows, 1):
        path = ROOT / item["local_path"]
        if item["status"] != "SAVED" or not path.exists():
            invalid.append(item["request_id"] + " missing_or_not_saved")
            continue
        with path.open("rb") as f:
            head = f.read(1024)
            f.seek(max(0, path.stat().st_size - 1024))
            tail = f.read()
        expected_last = f"31/12/{int(item['end_utc_exclusive'][:4])-1} 23:00".encode()
        tail_lines = tail.splitlines()
        if (not head.startswith((HEADER + "\r\n").encode()) or b"Response Buffer to exceed" in tail
                or not tail_lines or len(tail_lines[-1].split(b",")) != 6
                or tail_lines[-1].split(b",")[2] != expected_last):
            invalid.append(item["request_id"] + " incomplete_response")
            continue
        h = hashlib.sha256()
        with path.open("rb") as f:
            for block in iter(lambda: f.read(1024*1024), b""):
                h.update(block)
        if h.hexdigest() != item["sha256"]:
            invalid.append(item["request_id"] + " checksum")
            continue
        frame = pd.read_csv(path, dtype=str, keep_default_na=False)
        if frame.columns.tolist() != HEADER.split(",") or not frame["Site"].eq(item["site_code"]).all():
            invalid.append(item["request_id"] + " header_or_site")
            continue
        frame["timestamp"] = pd.to_datetime(frame["ReadingDateTime"], format="%d/%m/%Y %H:%M", utc=True, errors="coerce")
        if frame.timestamp.isna().any() or not frame.timestamp.dt.year.between(2016, 2025).all():
            invalid.append(item["request_id"] + " timestamp")
            continue
        frame["value"] = pd.to_numeric(frame["Value"].replace("", pd.NA), errors="coerce")
        if (frame.Value.ne("") & frame.value.isna()).any() or not frame.value.dropna().map(math.isfinite).all():
            invalid.append(item["request_id"] + " numeric_value")
            continue
        labels = frame.Species.drop_duplicates().tolist()
        codes = item["selected_source_species_codes"].split("|")
        if len(labels) != len(codes):
            invalid.append(item["request_id"] + " species_count")
            continue
        label_to_code = {SOURCE_TO_LABEL[code]: code for code in codes if code in SOURCE_TO_LABEL}
        if len(label_to_code) != len(codes) or set(labels) != set(label_to_code):
            invalid.append(item["request_id"] + " selected_species_label_mismatch")
            continue
        frame["year"] = frame.timestamp.dt.year
        frame["month"] = frame.timestamp.dt.month
        frame["observed"] = frame.value.notna()
        frame["negative"] = frame.value.lt(0).fillna(False)
        frame["duplicate"] = frame.duplicated(["Species", "timestamp"], keep="first")
        for (species, year, unit), group in frame.groupby(["Species", "year", "Units"], sort=True, dropna=False):
            obs = group.loc[group.observed].sort_values("timestamp")
            gaps = obs.timestamp.diff().dt.total_seconds().div(3600).sub(1).dropna()
            first = obs.timestamp.iloc[0] if len(obs) else None
            last = obs.timestamp.iloc[-1] if len(obs) else None
            start = pd.Timestamp(f"{year}-01-01", tz="UTC")
            end = pd.Timestamp(f"{year+1}-01-01", tz="UTC") - pd.Timedelta(hours=1)
            edgegaps = ([int((first-start).total_seconds()//3600), int((end-last).total_seconds()//3600)]
                        if first is not None else [int((end-start).total_seconds()//3600+1)])
            out.append({"request_id": item["request_id"], "site_code": item["site_code"],
                        "source_species_code": label_to_code[species], "source_species_label": species,
                        "year": int(year), "temporal_resolution": "hourly", "original_unit": unit,
                        "record_rows": len(group), "observed_rows": int(group.observed.sum()),
                        "blank_value_rows": int(group.value.isna().sum()),
                        "ratified_observed_rows": int((group.observed & group['Provisional or Ratified'].eq('R')).sum()),
                        "provisional_observed_rows": int((group.observed & group['Provisional or Ratified'].eq('P')).sum()),
                        "unknown_quality_observed_rows": int((group.observed & ~group['Provisional or Ratified'].isin(['R','P'])).sum()),
                        "negative_observed_rows": int(group.negative.sum()),
                        "negative_ratified_rows": int((group.negative & group['Provisional or Ratified'].eq('R')).sum()),
                        "negative_provisional_rows": int((group.negative & group['Provisional or Ratified'].eq('P')).sum()),
                        "longest_contiguous_blank_rows": "NOT_COMPUTED_FROM_RETURNED_ROWS",
                        "max_internal_missing_hours": int(gaps.max()) if len(gaps) else 0,
                        "max_calendar_missing_hours": max(edgegaps + ([int(gaps.max())] if len(gaps) else [0])),
                        "first_observed_timestamp_source": first.isoformat() if first is not None else "",
                        "last_observed_timestamp_source": last.isoformat() if last is not None else "",
                        "request_duplicate_site_species_timestamps": int(group.duplicate.sum()),
                        "data_source": item["local_path"],
                        "filter_rule": "all returned rows; numeric observations count finite values; negative values retained; R/P separate"})
        for (species, year, month, unit), group in frame.groupby(["Species", "year", "month", "Units"], sort=True, dropna=False):
            monthly_out.append({"request_id": item["request_id"], "site_code": item["site_code"],
                                "source_species_code": label_to_code[species], "source_species_label": species,
                                "year": int(year), "month": int(month), "original_unit": unit,
                                "record_rows": len(group), "observed_rows": int(group.observed.sum()),
                                "blank_value_rows": int(group.value.isna().sum()), "data_source": item["local_path"],
                                "filter_rule": "all returned rows; observed = finite numeric Value"})
        if index % 25 == 0 or index == len(rows):
            print("audited", index, len(rows), "partitions", flush=True)
    if out:
        write_csv(OUT / "source_inventory.csv", out)
        write_csv(OUT / "station_monthly_coverage.csv", monthly_out)
    print("audit rows", len(out), "invalid", invalid[:15], flush=True)
    if invalid:
        raise RuntimeError(f"source audit failed: {invalid[:15]}")
    return
    rows = read_csv(MANIFEST)
    out = []
    monthly_out = []
    invalid = []
    for item in rows:
        path = ROOT / item["local_path"]
        if item["status"] != "SAVED" or not path.exists():
            continue
        if not response_complete(path.read_bytes(), int(item["end_utc_exclusive"][:4])):
            invalid.append(item["request_id"] + " incomplete_response")
            continue
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        if sha != item["sha256"]:
            invalid.append(item["request_id"])
            continue
        counts = Counter()
        observed = Counter()
        qualities = Counter()
        negatives = Counter()
        negative_quality = Counter()
        month_rows = Counter()
        month_observed = Counter()
        blank_run = Counter()
        longest_blank_run = Counter()
        first_observed = {}
        last_observed = {}
        max_internal_gap = Counter()
        timestamps = set()
        returned_labels = []
        duplicates = 0
        samples = defaultdict(lambda: [None, None])
        with path.open(newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != HEADER.split(","):
                invalid.append(item["request_id"] + " header")
                continue
            for record in reader:
                if record["Species"] not in returned_labels:
                    returned_labels.append(record["Species"])
                try:
                    t = parse_laqn_hour(record["ReadingDateTime"])
                except ValueError:
                    invalid.append(item["request_id"] + " timestamp")
                    break
                if not 2016 <= t.year <= 2025 or record["Site"] != item["site_code"]:
                    invalid.append(item["request_id"] + " site/date")
                    break
                key = (record["Species"], t)
                if key in timestamps:
                    duplicates += 1
                timestamps.add(key)
                k = (record["Species"], t.year, record["Units"])
                counts[k] += 1
                mk = (record["Species"], t.year, t.month, record["Units"])
                month_rows[mk] += 1
                if record["Value"].strip():
                    value = float(record["Value"])
                    if not math.isfinite(value):
                        invalid.append(item["request_id"] + " nonfinite")
                        break
                    observed[k] += 1
                    month_observed[mk] += 1
                    qualities[(k, record["Provisional or Ratified"])] += 1
                    negatives[k] += value < 0
                    if value < 0:
                        negative_quality[(k, record["Provisional or Ratified"])] += 1
                    longest_blank_run[k] = max(longest_blank_run[k], blank_run[k])
                    blank_run[k] = 0
                    slot = samples[k]
                    slot[0] = min(slot[0], t) if slot[0] else t
                    slot[1] = max(slot[1], t) if slot[1] else t
                    gk = (record["Species"], t.year)
                    if gk in last_observed:
                        gap = int((t-last_observed[gk]).total_seconds() // 3600) - 1
                        if gap < 0:
                            if t != last_observed[gk]:
                                invalid.append(item["request_id"] + " unsorted_timestamp")
                                break
                        else:
                            max_internal_gap[gk] = max(max_internal_gap[gk], gap)
                    else:
                        first_observed[gk] = t
                    last_observed[gk] = t
                else:
                    blank_run[k] += 1
                    longest_blank_run[k] = max(longest_blank_run[k], blank_run[k])
        selected_codes = item["selected_source_species_codes"].split("|")
        if len(returned_labels) != len(selected_codes):
            invalid.append(item["request_id"] + " species_count")
            continue
        label_to_code = dict(zip(returned_labels, selected_codes))
        for (species, year, unit), count in sorted(counts.items()):
            key = (species, year, unit)
            gk = (species, year)
            start = datetime(year, 1, 1, tzinfo=timezone.utc)
            end_hour = datetime(year+1, 1, 1, tzinfo=timezone.utc) - timedelta(hours=1)
            calendar_gap = (max(max_internal_gap[gk], int((first_observed[gk]-start).total_seconds()//3600),
                                int((end_hour-last_observed[gk]).total_seconds()//3600))
                            if gk in first_observed else int((end_hour-start).total_seconds()//3600)+1)
            out.append({"request_id": item["request_id"], "site_code": item["site_code"],
                        "source_species_code": label_to_code[species], "source_species_label": species,
                        "year": year, "temporal_resolution": "hourly", "original_unit": unit,
                        "record_rows": count, "observed_rows": observed[key], "blank_value_rows": count-observed[key],
                        "ratified_observed_rows": qualities[(key, "R")], "provisional_observed_rows": qualities[(key, "P")],
                        "unknown_quality_observed_rows": observed[key] - qualities[(key, "R")] - qualities[(key, "P")],
                        "negative_observed_rows": negatives[key],
                        "negative_ratified_rows": negative_quality[(key, "R")],
                        "negative_provisional_rows": negative_quality[(key, "P")],
                        "longest_contiguous_blank_rows": longest_blank_run[key],
                        "max_internal_missing_hours": max_internal_gap[gk],
                        "max_calendar_missing_hours": calendar_gap,
                        "first_observed_timestamp_source": samples[key][0].isoformat() if samples[key][0] else "",
                        "last_observed_timestamp_source": samples[key][1].isoformat() if samples[key][1] else "",
                        "request_duplicate_site_species_timestamps": duplicates,
                        "data_source": item["local_path"], "filter_rule": "all rows returned by LAQN manual hourly CSV for 2016-2025; no value or QA filtering"})
        for (species, year, month, unit), n in sorted(month_rows.items()):
            key = (species, year, month, unit)
            monthly_out.append({"request_id": item["request_id"], "site_code": item["site_code"],
                                "source_species_code": label_to_code[species],
                                "source_species_label": species, "year": year, "month": month,
                                "original_unit": unit, "record_rows": n, "observed_rows": month_observed[key],
                                "blank_value_rows": n-month_observed[key], "data_source": item["local_path"],
                                "filter_rule": "all returned hourly CSV rows; observed means finite numeric Value"})
    if out:
        write_csv(OUT / "source_inventory.csv", out)
        write_csv(OUT / "station_monthly_coverage.csv", monthly_out)
    print("audited", len(out), "station-species-year-unit rows", "invalid", invalid[:15],
          "incomplete manifest requests", sum(r["status"] != "SAVED" for r in rows), flush=True)
    if invalid:
        raise RuntimeError(f"invalid source partitions: {invalid[:15]}")


def self_test():
    u = request_url("BQ9", ["PM10m", "PM25m"])
    assert "species1=PM10m" in u and "species2=PM25m" in u and "species6=" in u
    assert "start=1-jan-2016" in u and "end=1-jan-2026" in u
    assert len(MET_CODES) == len(set(MET_CODES))
    assert SOURCE_TO_LABEL["PM25m"] == "PM2.5" and SOURCE_TO_LABEL["FINE"] == "FINE"
    assert SOURCE_TO_LABEL["PM10m"] != SOURCE_TO_LABEL["DUSTm"]
    print("archive request tests passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "fetch", "audit", "self-test"))
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--limit", type=int, default=0, help="fetch at most N missing requests (0 means all)")
    args = parser.parse_args()
    globals()[args.action.replace("-", "_")](**({"workers": args.workers, "limit": args.limit} if args.action == "fetch" else {}))
