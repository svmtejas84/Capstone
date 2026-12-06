#!/usr/bin/env python3
"""Save immutable official L0B source documents with URL and SHA-256 manifest."""
import csv
import hashlib
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "l0b_sources"
OUT = ROOT / "results" / "gate_l0b"
RUN_LOG = ROOT / "logs" / "runs" / "l0b_sources.log"
SOURCES = {
    "laqn_2022_summary.pdf": "https://www.londonair.org.uk/london/reports/2022_LAQN_Report.pdf",
    "laqn_api_landing.html": "https://www.londonair.org.uk/LondonAir/API/Default.aspx",
    "laqn_api_terms_v1_1.pdf": "https://api.erg.ic.ac.uk/AirQuality/Information/Terms/pdf",
    "laqn_copyright.html": "https://www.londonair.org.uk/london/asp/copyright.asp",
    "laqn_ratification.html": "https://www.londonair.org.uk/london/asp/datasite.asp?site=BQ9&cbxspecies1=PM25m&day1=1&month1=jan&year1=2022&day2=1&month2=jan&year2=2023&res=6&period=hourly&info=rati",
    "laqn_download_help.html": "https://www.londonair.org.uk/london/asp/datasite.asp?site=BQ9&cbxspecies1=PM25m&day1=1&month1=jan&year1=2022&day2=1&month2=jan&year2=2023&res=6&period=hourly&info=help",
    "defra_mcerts.html": "https://uk-air.defra.gov.uk/networks/monitoring-methods?view=mcerts-scheme",
    "defra_aln.html": "https://uk-air.defra.gov.uk/networks/network-info?view=aln",
    "defra_licensing.html": "https://uk-air.defra.gov.uk/about-these-pages",
    "defra_ratified_changes.html": "https://uk-air.defra.gov.uk/data/changes-to-ratified-data",
    "defra_site_BL0.html": "https://uk-air.defra.gov.uk/networks/site-info?site_id=CLL2",
    "defra_site_BQ9.html": "https://uk-air.defra.gov.uk/networks/site-info?site_id=BEX",
    "defra_site_CD1.html": "https://uk-air.defra.gov.uk/networks/site-info?site_id=CA1",
    "defra_site_HP1.html": "https://uk-air.defra.gov.uk/networks/site-info?site_id=HP1",
    "defra_aurn_2024_qaqc.pdf": "https://uk-air.defra.gov.uk/assets/documents/reports/cat05/2509300426_2024_AURN_QAQC_Annual_Technical_Report_Issue_1.pdf",
}


def fetch(name, url):
    path = RAW / name
    if path.exists():
        return "cached"
    response = requests.get(url, timeout=60, headers={"User-Agent": "ST-PIGNN-London-L0B/1.0 research metadata audit"})
    response.raise_for_status()
    data = response.content
    if len(data) < 100 or (name.endswith(".pdf") and not data.startswith(b"%PDF")):
        raise ValueError(f"unexpected response for {url}")
    RAW.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="wb", dir=RAW, prefix=name + ".", suffix=".part", delete=False) as f:
        f.write(data)
        tmp = f.name
    try:
        os.link(tmp, path)
    except FileExistsError:
        return "cached"
    finally:
        os.unlink(tmp)
    return "downloaded"


def manifest():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, url in SOURCES.items():
        path = RAW / name
        if not path.exists():
            rows.append({"source_name": name, "url": url, "status": "MISSING", "sha256": "", "bytes": "", "retrieved_utc": ""})
            continue
        data = path.read_bytes()
        rows.append({"source_name": name, "url": url, "status": "SAVED", "sha256": hashlib.sha256(data).hexdigest(),
                     "bytes": len(data), "retrieved_utc": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat()})
    with (OUT / "official_sources_manifest.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("saved", sum(r["status"] == "SAVED" for r in rows), "of", len(rows))


if __name__ == "__main__":
    RUN_LOG.parent.mkdir(parents=True, exist_ok=True)
    for name, url in SOURCES.items():
        try:
            message = name + " " + fetch(name, url)
        except Exception as e:
            message = name + " FAILED " + repr(e)
        with RUN_LOG.open("a") as f:
            f.write(datetime.now(timezone.utc).isoformat() + " " + message + "\n")
        print(message, flush=True)
    manifest()
