#!/usr/bin/env python3
"""Terrain features from a bare-earth elevation model, shared by London and Bengaluru.

Why. Until now elevation entered the models only as one static number per station
(London: Copernicus GLO-30, a *surface* model that includes buildings; Bengaluru:
SRTM at the station's road node). Nothing used terrain where it matters physically:
between stations, for upwind/downwind transport. Air moving up a slope is slowed and
lifted, air drains down slopes at night, and a ridge between two stations blocks
near-surface exchange. This module turns a terrain raster into the quantities a
model needs for that:

  per station   ground elevation z (m), topographic position index TPI at 500 m and
                2 km (station minus mean ground in that radius: negative = valley or
                hollow, where pollution pools; positive = hill or ridge)
  per pair i→j  dz = z_j - z_i (m, positive = j is uphill of i), grade = dz/distance,
                barrier = highest rise of the ground profile above the straight line
                joining the two station ground levels (m, 0 = clear line of terrain)

Pairs are stored as full N x N matrices, so any edge set (k-NN graph, rewired, all
pairs for attention) can index them.

Two steps, because rasterio lives in an isolated environment (london/.deps):
  PYTHONPATH=london/.deps python london/model/terrain.py export SRC.tif OUT.npz
  python london/model/terrain.py ground IN.npz OUT.npz            # London: bare-earth approximation of the DSM
  python london/model/terrain.py build --city london|bangalore     # numpy/scipy/pyproj

London (7 Dec 2026): export greater_london_10km_copernicus_glo30_dsm.tif to dem/london_glo30_dsm.npz, then
`ground` it to dem/london_glo30_ground_filtered.npz (the EA 1 m LiDAR DTM service refused this server).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

LONDON = Path(__file__).resolve().parents[1]
ROOT = LONDON.parent
STATIC = LONDON/'data/processed/static'
SOURCES = {  # first existing raster wins; the bare-earth DTM is preferred
    'london': [STATIC/'dem/london_ea_lidar_dtm_20m.npz', STATIC/'dem/london_glo30_ground_filtered.npz'],
    'bangalore': [ROOT/'bangalore/data/dem/bangalore_srtm1.npz'],
}
PROFILE_STEP_M = 25.0
END_SKIP_M = 150.0  # ignore the first and last 150 m of a profile: station surroundings, not a ridge


def out_path(city):
    return STATIC/f'terrain_{city}.npz' if city == 'london' else ROOT/'bangalore/data/processed/terrain_bangalore.npz'


# ---------------------------------------------------------------- export (rasterio env)
def export(src, out):
    import rasterio
    with rasterio.open(src) as r:
        a = r.read(1, masked=True).astype('float32').filled(np.nan)
        np.savez_compressed(out, z=a, transform=np.array(r.transform)[:6], crs=r.crs.to_wkt(),
                            source=str(src), tags=json.dumps(r.tags()))
    print('exported', src, a.shape, np.nanmin(a), np.nanmax(a))


def ground(src, out):
    """Approximate bare earth from a 30 m DSM: grey opening over 7x7 pixels (~210 m) removes raised objects narrower
    than that (buildings, tree stands), then a 3x3 mean smooths the result."""
    from scipy import ndimage
    d = dict(np.load(src))
    z = d['z']; fill = np.where(np.isfinite(z), z, np.nanmax(z))
    g = ndimage.uniform_filter(ndimage.grey_opening(fill, size=(7, 7)), size=3)
    g[~np.isfinite(z)] = np.nan
    d['z'] = g.astype('float32')
    d['source'] = str(d['source']) + ' | grey opening 7x7 px (~210 m) + 3x3 mean: approximate bare earth'
    np.savez_compressed(out, **d)
    print('dsm-ground removed: median %.2f m, p95 %.2f m, max %.1f m' % tuple(np.nanpercentile(z - g, [50, 95, 100])))


# ---------------------------------------------------------------- sampling (main env)
class Raster:
    def __init__(self, path):
        from pyproj import CRS, Transformer
        d = np.load(path, allow_pickle=False)
        self.z, self.path = d['z'], str(path)
        a, b, c, dd, e, f = d['transform']
        self.inv = np.linalg.inv(np.array([[a, b, c], [dd, e, f], [0, 0, 1]]))
        self.crs = CRS.from_wkt(str(d['crs']))
        self.source = str(d['source']); self.tags = str(d['tags'])
        self._tf = {}
        self.Transformer = Transformer

    def sample(self, x, y, crs):
        """Bilinear ground elevation at points (x, y) given in `crs` (e.g. 'EPSG:32630')."""
        from scipy.ndimage import map_coordinates
        if crs not in self._tf:
            self._tf[crs] = self.Transformer.from_crs(crs, self.crs, always_xy=True)
        X, Y = self._tf[crs].transform(np.asarray(x, float), np.asarray(y, float))
        col, row, _ = self.inv @ np.vstack([X.ravel(), Y.ravel(), np.ones(X.size)])
        z = map_coordinates(self.z, [row - 0.5, col - 0.5], order=1, mode='nearest', cval=np.nan)
        outside = (row < 0) | (col < 0) | (row > self.z.shape[0]) | (col > self.z.shape[1])
        z[outside] = np.nan
        return z.reshape(np.shape(x))


def disk_mean(r, xy, crs, radius, step=30.0):
    g = np.arange(-radius, radius + step, step)
    gx, gy = np.meshgrid(g, g); keep = gx**2 + gy**2 <= radius**2
    gx, gy = gx[keep], gy[keep]
    return np.array([np.nanmean(r.sample(x + gx, y + gy, crs)) for x, y in xy])


def pair_terrain(r, xy, crs, z):
    n = len(xy); dz = z[None, :] - z[:, None]
    dist = np.linalg.norm(xy[None, :, :] - xy[:, None, :], axis=-1)
    barrier = np.zeros((n, n)); mean_abs_grade = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            L = dist[i, j]; k = max(int(L//PROFILE_STEP_M), 2)
            s = np.linspace(0, 1, k + 1)
            px = xy[i, 0] + s*(xy[j, 0] - xy[i, 0]); py = xy[i, 1] + s*(xy[j, 1] - xy[i, 1])
            prof = r.sample(px, py, crs)
            line = z[i] + s*(z[j] - z[i])
            inner = (s*L > END_SKIP_M) & ((1 - s)*L > END_SKIP_M)
            rise = (prof - line)[inner]
            barrier[i, j] = barrier[j, i] = max(0.0, float(np.nanmax(rise))) if rise.size and np.isfinite(rise).any() else 0.0
            g = np.abs(np.diff(prof))/(L/k)
            mean_abs_grade[i, j] = mean_abs_grade[j, i] = float(np.nanmean(g))
    with np.errstate(divide='ignore', invalid='ignore'):
        grade = np.where(dist > 0, dz/dist, 0.0)
    return dz, grade, barrier, mean_abs_grade, dist


def stations(city):
    """Station ids, coordinates (metres) and their CRS, from the arrays the models train on."""
    if city == 'london':
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from context import ARR
        z = np.load(ARR)
        return z['station_ids'].astype(str), z['coordinates'].astype(float), 'EPSG:32630', z['elevation_m'].astype(float)
    z = np.load(ROOT/'bangalore/final_blr_results/controlled_validation_v3/data_manifests/data_v3_causal_arrays.npz', allow_pickle=True)
    ids = z['station_ids'].astype(str)  # the V5 final model's arrays and station order
    return ids, z['coordinates'].astype(float), 'EPSG:32643', z['elevation_m'].astype(float)


def build(city):
    src = next((p for p in SOURCES[city] if p.exists()), None)
    if src is None:
        sys.exit(f'no terrain raster for {city}: export one of {SOURCES[city]}')
    r = Raster(src)
    ids, xy, crs, old = stations(city)
    z = r.sample(xy[:, 0], xy[:, 1], crs)
    assert np.isfinite(z).all(), 'station outside the terrain raster'
    tpi500 = z - disk_mean(r, xy, crs, 500); tpi2k = z - disk_mean(r, xy, crs, 2000)
    dz, grade, barrier, mag, dist = pair_terrain(r, xy, crs, z)
    out = out_path(city); out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, station_ids=ids, xy=xy, crs=crs, z=z, tpi500=tpi500, tpi2000=tpi2k, dz=dz, grade=grade,
                        barrier=barrier, mean_abs_grade=mag, distance=dist, previous_elevation=old, source=r.source)
    summary = dict(city=city, raster=str(src.relative_to(ROOT)), source=r.source, stations=len(ids),
                   ground_m=dict(min=float(z.min()), max=float(z.max()), sd=float(z.std())),
                   previous_minus_ground_m=dict(mean=float(np.mean(old - z)), max=float(np.max(old - z)),
                                                min=float(np.min(old - z))),
                   tpi500_m=dict(min=float(tpi500.min()), max=float(tpi500.max())),
                   tpi2000_m=dict(min=float(tpi2k.min()), max=float(tpi2k.max())))
    print(json.dumps(summary, indent=1))
    (out.with_suffix('.json')).write_text(json.dumps(summary, indent=1) + '\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('export'); e.add_argument('src'); e.add_argument('out')
    g = sub.add_parser('ground'); g.add_argument('src'); g.add_argument('out')
    b = sub.add_parser('build'); b.add_argument('--city', choices=['london', 'bangalore'], required=True)
    a = ap.parse_args()
    {'export': lambda: export(a.src, a.out), 'ground': lambda: ground(a.src, a.out), 'build': lambda: build(a.city)}[a.cmd]()
