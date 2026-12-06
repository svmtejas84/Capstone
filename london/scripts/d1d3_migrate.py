#!/usr/bin/env python3
"""Verified, restartable London-only directory migration with legacy path links.

Copies and verifies before changing any old path. Historical manifests are left
immutable and remain resolvable through compatibility symlinks.
"""
import argparse
import csv
import hashlib
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAIRS = (
    ("data/raw/historical_laqn", "data/raw/air_quality/laqn/historical_laqn"),
    ("data/raw/laqn", "data/raw/air_quality/laqn/legacy_api"),
    ("data/raw/l0b_quality", "data/raw/air_quality/laqn/l0b_quality"),
    ("data/raw/l0b_sources", "data/raw/metadata/l0b_sources"),
    ("data/raw/l0c_sources", "data/raw/metadata/l0c_sources"),
    ("data/processed/hourly_pollutants", "data/processed/air_quality/hourly_pollutants"),
    ("data/interim/dem", "data/processed/static/dem"),
)


def tree_fingerprint(path):
    n = size = 0
    digest = hashlib.sha256()
    for item in sorted(p for p in path.rglob("*") if p.is_file()):
        rel = item.relative_to(path).as_posix()
        h = hashlib.sha256()
        with item.open("rb") as f:
            for block in iter(lambda: f.read(1024*1024), b""):
                h.update(block)
        digest.update(rel.encode() + b"\0" + h.hexdigest().encode() + b"\n")
        n += 1
        size += item.stat().st_size
    return n, size, digest.hexdigest()


def ensure_dirs():
    for rel in ("data/raw/air_quality/laqn", "data/raw/air_quality/aurn",
                "data/raw/meteorology/operational_forecasts", "data/raw/meteorology/observations",
                "data/raw/meteorology/reanalysis", "data/raw/metadata",
                "data/processed/air_quality", "data/processed/meteorology",
                "data/processed/static", "data/processed/integrated",
                "data/processed/candidate_datasets"):
        (ROOT / rel).mkdir(parents=True, exist_ok=True)


def migrate(dry_run=False):
    ensure_dirs()
    rows = []
    for old_rel, new_rel in PAIRS:
        old, new = ROOT / old_rel, ROOT / new_rel
        backup = old.with_name(old.name + ".d1d3_backup")
        if old.is_symlink():
            if old.resolve() != new.resolve() or not new.is_dir():
                raise RuntimeError(f"broken/misdirected legacy link: {old}")
            n, size, fingerprint = tree_fingerprint(new)
            state = "ALREADY_MIGRATED"
        else:
            source = backup if backup.exists() else old
            if not source.is_dir():
                raise FileNotFoundError(source)
            before = tree_fingerprint(source)
            if not new.exists() and not dry_run:
                shutil.copytree(source, new, copy_function=shutil.copy2)
            if new.exists() and tree_fingerprint(new) != before:
                raise RuntimeError(f"copy verification failed: {old_rel}")
            n, size, fingerprint = before
            state = "PLANNED" if dry_run else "COPIED_VERIFIED"
            if not dry_run:
                if old.exists() and not backup.exists():
                    old.rename(backup)
                old.symlink_to(os.path.relpath(new, old.parent), target_is_directory=True)
                if old.resolve() != new.resolve() or tree_fingerprint(old) != before:
                    raise RuntimeError(f"legacy path verification failed: {old_rel}")
                shutil.rmtree(backup)
                state = "MIGRATED_VERIFIED"
        rows.append({"original_relative_path": old_rel, "physical_relative_path": new_rel,
                     "legacy_path_kind": "relative_symlink" if not dry_run else "planned",
                     "file_count": n, "bytes": size, "tree_sha256": fingerprint,
                     "status": state, "verified_utc": datetime.now(timezone.utc).isoformat(),
                     "policy": "copy+hash verify; legacy path link preserves immutable historical manifests"})
        print(state, old_rel, "->", new_rel, n, size, flush=True)
    if not dry_run:
        out = ROOT / "results/data_engineering/migration_record.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true")
    migrate(p.parse_args().dry_run)
