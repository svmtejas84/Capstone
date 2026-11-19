#!/usr/bin/env python3
"""Fetch and clip two Copernicus GLO-30 DSM tiles for Greater London."""
import argparse
import csv
import hashlib
import json
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "dem"
INTERIM = ROOT / "data" / "interim" / "dem"
OUT = ROOT / "results" / "historical_acquisition"
LOG = ROOT / "logs" / "runs" / "historical_dem.jsonl"
MANIFEST = OUT / "dem_source_manifest.csv"
BOUNDARY = RAW / "gla_boundary_source.geojson"
BOUNDARY_URL = "https://gis.london.gov.uk/arcgis/rest/services/apps/planning_data_map_02/FeatureServer/303/query?where=1%3D1&outFields=*&f=geojson"
LAYER_URL = "https://gis.london.gov.uk/arcgis/rest/services/apps/planning_data_map_02/FeatureServer/303?f=pjson"
TILES = ("Copernicus_DSM_COG_10_N51_00_W001_00_DEM", "Copernicus_DSM_COG_10_N51_00_E000_00_DEM")
BASE = "https://copernicus-dem-30m.s3.amazonaws.com"


def tile_url(name):
    return f"{BASE}/{name}/{name}.tif"


def write_manifest(rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with MANIFEST.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def plan():
    rows = []
    for name, url, path, expected in [("gla_boundary", BOUNDARY_URL, BOUNDARY, 454313),
                                      ("gla_layer_metadata", LAYER_URL, RAW / "gla_layer_metadata.json", 7303)] + [
        (x, tile_url(x), RAW / (x + ".tif"), n) for x, n in zip(TILES, (32682214, 30935520))]:
        data = path.read_bytes() if path.exists() else None
        rows.append({"source_name": name, "url": url, "local_path": str(path.relative_to(ROOT)),
                     "status": "SAVED" if data else "PLANNED", "expected_bytes_from_head": expected,
                     "bytes": len(data) if data else "", "sha256": hashlib.sha256(data).hexdigest() if data else "",
                     "retrieved_utc": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat() if data else ""})
    write_manifest(rows)
    print("DEM planned", len(rows), "sources; saved", sum(r["status"] == "SAVED" for r in rows))


def fetch():
    if not MANIFEST.exists():
        raise FileNotFoundError("run plan before fetch")
    rows = list(csv.DictReader(MANIFEST.open()))
    LOG.parent.mkdir(parents=True, exist_ok=True)
    for row in rows:
        path = ROOT / row["local_path"]
        if path.exists():
            data_hash = hashlib.sha256(path.read_bytes()).hexdigest()
            if row["sha256"] and data_hash != row["sha256"]:
                raise ValueError(f"source hash changed: {path}")
            status = "CACHED"
        else:
            error = None
            for attempt in range(3):
                try:
                    response = requests.get(row["url"], timeout=120, stream=True,
                                            headers={"User-Agent": "ST-PIGNN-London-L1-DATA/1.0 DEM acquisition"})
                    response.raise_for_status()
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=path.name + ".", suffix=".part", delete=False) as f:
                        for chunk in response.iter_content(chunk_size=1024 * 1024):
                            if chunk:
                                f.write(chunk)
                        temp = f.name
                    try:
                        os.link(temp, path)
                    except FileExistsError:
                        pass
                    finally:
                        os.unlink(temp)
                    if row["source_name"] in TILES and path.read_bytes()[:4] not in (b"II*\x00", b"MM\x00*"):
                        raise ValueError("not a TIFF")
                    status = "DOWNLOADED"
                    break
                except Exception as exc:
                    error = repr(exc)
                    time.sleep(2 ** attempt)
            else:
                status = "FAILED " + str(error)
        with LOG.open("a") as f:
            f.write(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "source_name": row["source_name"], "status": status}) + "\n")
        print(row["source_name"], status, flush=True)
    plan()
    if any(r["status"] != "SAVED" for r in csv.DictReader(MANIFEST.open())):
        raise RuntimeError("DEM source acquisition incomplete")


def build():
    import numpy as np
    import rasterio
    from pyproj import Transformer
    from rasterio.features import geometry_mask
    from rasterio.merge import merge
    from rasterio.transform import rowcol
    from shapely.geometry import mapping, shape
    from shapely.ops import transform

    sources = [RAW / (name + ".tif") for name in TILES]
    if not all(p.exists() for p in sources):
        raise FileNotFoundError("DEM source tiles missing")
    features = json.loads(BOUNDARY.read_bytes())["features"]
    assert len(features) == 1
    boundary = shape(features[0]["geometry"])
    assert boundary.is_valid and not boundary.is_empty
    forward = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True).transform
    inverse = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True).transform
    buffered = transform(inverse, transform(forward, boundary).buffer(10000))
    bounds = buffered.bounds
    assert -1 < bounds[0] < 0 < bounds[2] < 1 and 51 < bounds[1] < bounds[3] < 52
    with rasterio.open(sources[0]) as west, rasterio.open(sources[1]) as east:
        assert west.crs == east.crs and west.crs.to_epsg() == 4326
        assert west.res == east.res and west.count == east.count == 1
        raster, affine = merge([west, east], bounds=bounds, nodata=-9999, method="first")
        data = raster[0].astype("float32")
        inside = geometry_mask([mapping(buffered)], out_shape=data.shape, transform=affine, invert=True)
        data[~inside] = -9999
        profile = west.profile.copy()
    profile.update(driver="GTiff", height=data.shape[0], width=data.shape[1], transform=affine,
                   count=1, dtype="float32", nodata=-9999, tiled=True, blockxsize=512, blockysize=512,
                   compress="deflate", predictor=3)
    INTERIM.mkdir(parents=True, exist_ok=True)
    output = INTERIM / "greater_london_10km_copernicus_glo30_dsm.tif"
    temp = INTERIM / (output.name + ".part")
    if not output.exists():
        with rasterio.open(temp, "w", **profile) as dst:
            dst.write(data, 1)
            dst.update_tags(source="Copernicus DEM GLO-30 Public 2021", representation="digital surface model",
                            vertical_datum="EGM2008", boundary_source=BOUNDARY_URL, buffer_m=10000)
        os.replace(temp, output)
    valid = data != -9999
    assert valid.any()
    sites = json.loads((ROOT / "data" / "raw" / "laqn" / "site_species.json").read_bytes())["Sites"]["Site"]
    records = []
    with rasterio.open(output) as src:
        assert src.crs.to_epsg() == 4326 and src.nodata == -9999
        for site in sites:
            code = site["@SiteCode"]
            try:
                # The LAQN feed's oddly named *WGS84 fields are projected values;
                # its plain Latitude/Longitude fields are geographic degrees.
                lat = float(site["@Latitude"])
                lon = float(site["@Longitude"])
                if not (49 <= lat <= 61 and -9 <= lon <= 3):
                    raise ValueError("not UK geographic degrees")
            except (ValueError, KeyError):
                records.append({"site_code": code, "latitude_wgs84": "", "longitude_wgs84": "", "sample_status": "INVALID_COORDINATES", "elevation_m_egm2008": ""})
                continue
            if not (src.bounds.left <= lon < src.bounds.right and src.bounds.bottom < lat <= src.bounds.top):
                status, value = "OUTSIDE_RASTER_BOUNDS", ""
            else:
                rr, cc = rowcol(src.transform, lon, lat)
                sampled = next(src.sample([(lon, lat)]))[0]
                direct = src.read(1, window=rasterio.windows.Window(cc, rr, 1, 1))[0, 0]
                assert np.isclose(sampled, direct, equal_nan=True)
                if not np.isfinite(sampled) or sampled == src.nodata:
                    status, value = "NODATA_OR_OUTSIDE_BUFFER", ""
                else:
                    status, value = "SAMPLED", f"{sampled:.4f}"
            records.append({"site_code": code, "site_name": site.get("@SiteName", ""), "latitude_wgs84": lat,
                            "longitude_wgs84": lon, "sample_status": status, "elevation_m_egm2008": value,
                            "source_raster": str(output.relative_to(ROOT)), "sampling_method": "nearest native raster cell at WGS84 lon/lat; no interpolation"})
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "dem_station_elevations.csv").open("w", newline="") as f:
        fields = ["site_code", "site_name", "latitude_wgs84", "longitude_wgs84", "sample_status", "elevation_m_egm2008", "source_raster", "sampling_method"]
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(records)
    stats = {"raster_path": str(output.relative_to(ROOT)), "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
             "bytes": output.stat().st_size, "crs": str(src.crs), "bounds": list(src.bounds), "pixel_size_degrees": list(src.res),
             "width": src.width, "height": src.height, "nodata_value": src.nodata, "nodata_cells": int((~valid).sum()),
             "valid_cells": int(valid.sum()), "valid_min_m": float(data[valid].min()), "valid_max_m": float(data[valid].max()),
             "station_status_counts": {k: sum(r["sample_status"] == k for r in records) for k in sorted({r["sample_status"] for r in records})},
             "buffer_m": 10000, "boundary_bounds_wgs84": list(boundary.bounds), "buffered_bounds_wgs84": list(bounds),
             "rasterio_version": rasterio.__version__, "numpy_version": np.__version__}
    (OUT / "dem_spatial_metadata.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps(stats, indent=2))


def self_test():
    import rasterio
    from rasterio.transform import from_origin, rowcol
    aff = from_origin(-1, 52, 0.01, 0.01)
    assert rowcol(aff, -0.995, 51.995) == (0, 0)
    assert rowcol(aff, -0.985, 51.985) == (1, 1)
    print("DEM coordinate and sampling tests passed", rasterio.__version__)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "fetch", "build", "self-test"))
    args = parser.parse_args()
    globals()[args.action.replace("-", "_")]()
