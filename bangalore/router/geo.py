"""Coordinate helpers shared by the web-app modules (UTM zone 43N is Bengaluru's metric CRS)."""
from __future__ import annotations

import math

from pyproj import Transformer

_TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)
_TO_WGS = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)


def wgs84_to_utm(lon, lat):
	return _TO_UTM.transform(lon, lat)


def utm_to_wgs84(x, y):
	return _TO_WGS.transform(x, y)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
	r = 6_371_000.0
	p1, p2 = math.radians(lat1), math.radians(lat2)
	dp, dl = p2 - p1, math.radians(lon2 - lon1)
	h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
	return 2 * r * math.asin(math.sqrt(h))


def destination_point(lat: float, lon: float, bearing_deg: float, distance_m: float) -> tuple[float, float]:
	r = 6_371_000.0
	b = math.radians(bearing_deg)
	p1, l1 = math.radians(lat), math.radians(lon)
	d = distance_m / r
	p2 = math.asin(math.sin(p1) * math.cos(d) + math.cos(p1) * math.sin(d) * math.cos(b))
	l2 = l1 + math.atan2(math.sin(b) * math.sin(d) * math.cos(p1), math.cos(d) - math.sin(p1) * math.sin(p2))
	return math.degrees(p2), math.degrees(l2)
