#!/usr/bin/env python3
"""Fetch one planned CDS ERA5 partition without overwriting source data.

One validated sample permits a single annual pilot; both samples are required
before any further annual or monthly acquisition.
CDS credentials are read by cdsapi from the user's private configuration.
"""
import argparse
import csv
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "results/d4_meteorology/cds_era5_request_plan.csv"
SAMPLE_VALIDATION = ROOT / "results/d4_meteorology/sample_validation.json"
CAP = 1_073_741_824
LOG = ROOT / "logs/runs/d4_cds_requests.jsonl"


def log_event(request_id, event, detail=""):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as handle:
        handle.write(json.dumps({"utc":datetime.now(timezone.utc).isoformat(),"request_id":request_id,
                                 "event":event,"detail":detail},sort_keys=True)+"\n")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_manifest(manifest=MANIFEST):
    with manifest.open(newline="") as handle:
        return list(csv.DictReader(handle))


def write_manifest(rows, manifest=MANIFEST):
    temporary = manifest.with_suffix(".csv.part")
    with temporary.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader(); writer.writerows(rows)
        handle.flush(); os.fsync(handle.fileno())
    os.replace(temporary, manifest)


def preflight(rows, selected):
    if selected["kind"] == "SAMPLE":
        return
    if not SAMPLE_VALIDATION.exists():
        raise RuntimeError("monthly acquisition requires sample_validation.json")
    audit = json.loads(SAMPLE_VALIDATION.read_text())
    fully_validated=(audit.get("status")=="PASS" and
        set(audit.get("sample_request_ids", []))=={"sample_20220115","sample_20230715"})
    initial_pilot=(audit.get("status")=="PASS_INITIAL" and
        audit.get("sample_request_ids")==["sample_20220115"] and
        selected["kind"]=="ANNUAL" and selected["request_id"]=="era5_2021_annual")
    if not (fully_validated or initial_pilot):
        raise RuntimeError("two samples required, except one validated 2021 annual pilot")
    saved = sum(int(r["bytes"] or 0) for r in rows if r["status"] in ("SAVED", "CACHED"))
    estimate=int(audit.get("estimated_max_month_bytes", CAP))*(12 if selected["kind"]=="ANNUAL" else 1)
    if saved + estimate > CAP:
        raise RuntimeError("1 GiB raw-transfer cap would be exceeded")


def fetch(request_id, manifest=MANIFEST):
    rows = read_manifest(manifest)
    selected = next((row for row in rows if row["request_id"] == request_id), None)
    if selected is None:
        raise ValueError("request ID is not in the frozen D4 plan")
    preflight(rows, selected)
    path = ROOT / selected["target_path"]
    if path.exists():
        digest = sha256(path)
        if selected["sha256"] and digest != selected["sha256"]:
            raise RuntimeError("existing raw file hash mismatch; refusing overwrite")
        selected.update(status="CACHED", bytes=path.stat().st_size, sha256=digest)
        write_manifest(rows,manifest)
        log_event(request_id,"CACHED",digest)
        print("CACHED", request_id, path.stat().st_size, digest)
        return
    if selected["status"] in ("SAVED","CACHED","SUBMITTED_PENDING","QUEUED","RUNNING","COMPLETED"):
        raise RuntimeError("existing provider request must be recovered; refusing duplicate submission: " + request_id)
    ledger=ROOT/"results/d4_meteorology/cds_request_ledger.csv"
    if ledger.exists():
        with ledger.open(newline="") as handle:
            prior=next((r for r in csv.DictReader(handle) if r["plan_id"]==request_id),None)
        if prior and prior["provider_request_id"] and prior["last_observed_status"] not in ("FAILED","EXPIRED"):
            raise RuntimeError("provider request ID exists in ledger; recover by ID: " + request_id)
    import cdsapi
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".part")
    if temporary.exists():
        raise RuntimeError("partial target exists; inspect before restarting: " + str(temporary))
    client = cdsapi.Client(quiet=True, progress=False, timeout=60, retry_max=5, sleep_max=10)
    log_event(request_id,"REQUEST_STARTED",selected["dataset"])
    try:
        client.retrieve(selected["dataset"], json.loads(selected["request_json"]), str(temporary))
        with temporary.open("rb") as handle:
            signature = handle.read(4)
        if signature != b"GRIB" or temporary.stat().st_size == 0:
            raise RuntimeError("CDS response is not a validated GRIB source file")
        if temporary.stat().st_size > (50_000_000 if selected["kind"] == "SAMPLE" else CAP):
            raise RuntimeError("source file exceeds bounded size cap")
        digest = sha256(temporary)
        os.link(temporary, path)
        temporary.unlink()
        selected.update(status="SAVED", bytes=path.stat().st_size, sha256=digest,
                        retrieved_utc=datetime.now(timezone.utc).isoformat(),
                        note="immutable CDS response; GRIB metadata validation pending" if selected["kind"] == "SAMPLE" else "immutable monthly CDS response")
        write_manifest(rows,manifest)
        log_event(request_id,"SAVED",f"{path.stat().st_size} bytes; sha256={digest}")
        print("SAVED", request_id, path.stat().st_size, digest)
    except Exception:
        log_event(request_id,"FAILED_OR_INTERRUPTED",str(temporary))
        if temporary.exists():
            print("PARTIAL_FILE_RETAINED", temporary)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("request_id", help="exact request_id from selected request manifest")
    parser.add_argument("--manifest",type=Path,default=MANIFEST)
    args=parser.parse_args()
    fetch(args.request_id,args.manifest)
