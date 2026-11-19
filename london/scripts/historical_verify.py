#!/usr/bin/env python3
"""Verify every archived source and analytical checksum against small manifests."""
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/historical_acquisition"


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            digest.update(block)
    return digest.hexdigest()


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def run():
    checks = []
    for name in ("acquisition_manifest.csv", "partial_2026_manifest.csv", "dem_source_manifest.csv",
                 "processed_parquet_manifest.csv", "partial_2026_parquet_manifest.csv"):
        manifest = OUT / name
        if not manifest.exists():
            continue
        for r in rows(manifest):
            if "status" in r and r["status"] != "SAVED":
                checks.append((name, r["local_path"], "NOT_SAVED"))
                continue
            path = ROOT / r["local_path"]
            status = "MISSING" if not path.exists() else "OK" if sha(path) == r["sha256"] else "HASH_MISMATCH"
            checks.append((name, r["local_path"], status))
    for r in rows(OUT / "form_source_manifest.csv"):
        path = ROOT / "data/raw/historical_laqn/forms" / (r["site_code"] + ".html")
        status = "MISSING" if not path.exists() else "OK" if sha(path) == r["sha256"] else "HASH_MISMATCH"
        checks.append(("form_source_manifest.csv", str(path.relative_to(ROOT)), status))
    prior = [
        (ROOT / "results/gate_l0/source_manifest.csv", lambda r: ROOT / r["path"]),
        (ROOT / "results/gate_l0b/quality_csv_manifest.csv", lambda r: ROOT / "data/raw/l0b_quality" / f"{r['site_code']}_{r['year']}.csv"),
        (ROOT / "results/gate_l0b/official_sources_manifest.csv", lambda r: ROOT / "data/raw/l0b_sources" / r["source_name"]),
        (ROOT / "results/gate_l0c/additional_sources_manifest.csv", lambda r: ROOT / "data/raw/l0c_sources" / r["source_name"]),
    ]
    for manifest, path_for in prior:
        for r in rows(manifest):
            path = path_for(r)
            status = "MISSING" if not path.exists() else "OK" if sha(path) == r["sha256"] else "HASH_MISMATCH"
            checks.append((str(manifest.relative_to(ROOT)), str(path.relative_to(ROOT)), status))
    raster = json.loads((OUT / "dem_spatial_metadata.json").read_text())
    path = ROOT / raster["raster_path"]
    checks.append(("dem_spatial_metadata.json", raster["raster_path"],
                   "MISSING" if not path.exists() else "OK" if sha(path) == raster["sha256"] else "HASH_MISMATCH"))
    result = {"verified_utc": datetime.now(timezone.utc).isoformat(), "files_checked": len(checks),
              "status_counts": {s: sum(x[2] == s for x in checks) for s in sorted({x[2] for x in checks})},
              "problems": [{"manifest": a, "local_path": b, "status": c} for a, b, c in checks if c != "OK"]}
    (OUT / "checksum_verification.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    if result["problems"]:
        raise RuntimeError("source integrity or acquisition completeness problem")


if __name__ == "__main__":
    run()
