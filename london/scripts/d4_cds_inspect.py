#!/usr/bin/env python3
"""Read-only GRIB metadata inspection for the bounded ERA5 source sample."""
import argparse
import collections
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def inspect(path):
    import rasterio
    path = path.resolve()
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    # GDAL's default GRIB unit label can say Celsius while returning Kelvin
    # values in this environment. Read without unit normalization and verify
    # the native unit separately with ecCodes before any processing.
    with rasterio.Env(GRIB_NORMALIZE_UNITS="NO"), rasterio.open(path) as src:
        tags = [src.tags(index) for index in range(1, src.count + 1)]
        keys = sorted({key for entry in tags for key in entry})
        output = {
            "path": str(path.relative_to(ROOT)), "bytes": path.stat().st_size, "sha256": digest,
            "driver": src.driver, "crs": str(src.crs), "width": src.width, "height": src.height,
            "band_count": src.count, "bounds": list(src.bounds), "transform": list(src.transform),
            "nodata": src.nodata, "tag_keys": keys,
            "description_examples": list(src.descriptions[:8]),
            "tag_examples": tags[:8],
            "tag_value_counts": {key: dict(collections.Counter(entry.get(key, "") for entry in tags))
                                 for key in keys if key.startswith("GRIB_") and
                                 key in ("GRIB_ELEMENT", "GRIB_UNIT", "GRIB_SHORT_NAME")},
            "valid_time_examples": sorted({entry.get("GRIB_VALID_TIME", "") for entry in tags})[:5],
        }
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.path), indent=2))
