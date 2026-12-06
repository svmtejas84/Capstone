#!/usr/bin/env python3
"""Archive the bounded additional official L0C documents without replacing files."""
import csv
import hashlib
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "l0c_sources"
OUT = ROOT / "results" / "gate_l0c"
LOG = ROOT / "logs" / "runs" / "l0c_sources.log"
SOURCES = {
    "defra_qaqc_procedures_2023.pdf": "https://uk-air.defra.gov.uk/assets/documents/reports/cat09/2309281140_All_Networks_QAQC_Document_2023.pdf",
    "defra_aqeg_pm25_2012.pdf": "https://uk-air.defra.gov.uk/assets/documents/reports/aqeg/pb13837-aqeg-fine-particle-matter-20121220.pdf",
    "defra_pm_equivalence_2024.pdf": "https://uk-air.defra.gov.uk/assets/documents/reports/cat05/2509300425_2024_Ongoing_Particulate_Matter_Equivalence_Report.pdf",
}


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    manifest_path = OUT / "additional_sources_manifest.csv"
    if manifest_path.exists():
        with manifest_path.open() as f:
            previous = {r["source_name"]: r for r in csv.DictReader(f)}
    else:
        previous = {}
    rows = []
    for name, url in SOURCES.items():
        path = RAW / name
        if path.exists() and name in previous and previous[name]["status"] == "SAVED":
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != previous[name]["sha256"]:
                raise ValueError(f"cached source hash changed: {path}")
        status = "CACHED"
        if not path.exists():
            try:
                response = requests.get(url, timeout=90, headers={"User-Agent": "ST-PIGNN-London-L0C/1.0 research evidence audit"})
                response.raise_for_status()
                if not response.content.startswith(b"%PDF"):
                    raise ValueError("response is not a PDF")
                with tempfile.NamedTemporaryFile(mode="wb", dir=RAW, prefix=name + ".", suffix=".part", delete=False) as f:
                    f.write(response.content)
                    temp = f.name
                try:
                    os.link(temp, path)
                except FileExistsError:
                    pass
                finally:
                    os.unlink(temp)
                status = "DOWNLOADED"
            except Exception as exc:
                status = "FAILED " + repr(exc)
        with LOG.open("a") as f:
            f.write(datetime.now(timezone.utc).isoformat() + " " + name + " " + status + "\n")
        print(name, status, flush=True)
        data = path.read_bytes() if path.exists() else None
        rows.append({"source_name": name, "url": url, "status": "SAVED" if data else "MISSING",
                     "sha256": hashlib.sha256(data).hexdigest() if data else "", "bytes": len(data) if data else "",
                     "retrieved_utc": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat() if data else ""})
    with manifest_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    assert all(r["status"] == "SAVED" for r in rows), "source retrieval incomplete"


if __name__ == "__main__":
    main()
