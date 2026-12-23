"""Street-level PM2.5 field on every road arc, from the live snapshot.

Two steps, both cheap enough to redo on every refresh:

1. Background field. Inverse-distance weighting (power 2, 500 m distance floor) of
   every observation onto each arc midpoint. Ground monitors carry full weight; CAMS
   model grid points carry 0.15 weight, so they only matter where no monitor is near.

2. Near-road increment. Monitors sit back from traffic; air on a busy road is
   dirtier than the urban background. The increment grows with road class and is
   diluted by wind:  c_arc = c_bg * (1 + r_class / (1 + 0.25 * wind_speed)).
   r_class runs from 0.35 on motorways to 0 on residential streets. These are
   modelling assumptions within the 10-40 % near-road PM2.5 excess reported in the
   literature, not fitted values; they are listed in ROAD_INCREMENT and are shown
   to the user on the Methodology page.

The research ST-PIGNN is not used here: it needs a 12-hour window of station
features at every node, which a live feed of a few monitors cannot supply.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Any

import numpy as np

from router.geo import wgs84_to_utm
from router.road_network import RoadNetwork

ROAD_INCREMENT = {
	"motorway": 0.35, "motorway_link": 0.30, "trunk": 0.30, "trunk_link": 0.25,
	"primary": 0.25, "primary_link": 0.20, "secondary": 0.18, "secondary_link": 0.15,
	"tertiary": 0.10, "tertiary_link": 0.08, "unclassified": 0.05, "road": 0.05,
	"busway": 0.20, "residential": 0.0, "living_street": 0.0,
}
GROUND_WEIGHT = 1.0
MODEL_WEIGHT = 0.15
DISTANCE_FLOOR_M = 500.0
MODEL_NAME = "Live IDW field + near-road increment"


@dataclass
class ExposureField:
	key: str
	concentration: np.ndarray      # ug/m3 per arc
	background: np.ndarray         # ug/m3 per arc before the road increment
	wind_speed: float
	wind_direction: float
	n_ground: int
	n_model: int

	def describe(self) -> dict[str, Any]:
		return {
			"name": MODEL_NAME,
			"pollutant": "PM2.5",
			"unit": "ug/m3",
			"ground_points": self.n_ground,
			"model_points": self.n_model,
			"wind_speed_ms": round(self.wind_speed, 2),
			"wind_direction_deg": round(self.wind_direction, 1),
			"road_increment": ROAD_INCREMENT,
			"city_median_ug_m3": round(float(np.median(self.concentration)), 1),
		}


def build_field(net: RoadNetwork, snapshot: dict[str, Any]) -> ExposureField:
	points = [p for p in snapshot.get("points", []) if p.get("pm25") is not None]
	weather = snapshot.get("weather") or {}
	wind_speed = float(weather.get("wind_speed_10m") or 0.0)
	wind_dir = float(weather.get("wind_direction_10m") or 0.0)
	key = f"{snapshot.get('fetched_at')}|{snapshot.get('mode')}|{len(points)}"

	if not points:
		bg = np.full(net.n_edges, 0.0)
		n_ground = n_model = 0
	else:
		lats = np.array([p["lat"] for p in points])
		lons = np.array([p["lon"] for p in points])
		px, py = wgs84_to_utm(lons, lats)
		vals = np.array([float(p["pm25"]) for p in points])
		kind_w = np.array([GROUND_WEIGHT if p.get("kind") == "ground" else MODEL_WEIGHT for p in points])
		num = np.zeros(net.n_edges)
		den = np.zeros(net.n_edges)
		for k in range(len(points)):
			d2 = (net.mid_x - px[k]) ** 2 + (net.mid_y - py[k]) ** 2
			w = kind_w[k] / np.maximum(d2, DISTANCE_FLOOR_M ** 2)
			num += w * vals[k]
			den += w
		bg = num / np.maximum(den, 1e-30)
		n_ground = int(sum(1 for p in points if p.get("kind") == "ground"))
		n_model = len(points) - n_ground

	inc_by_class = np.array([ROAD_INCREMENT.get(c, 0.05) for c in net.categories])[net.highway]
	conc = bg * (1.0 + inc_by_class / (1.0 + 0.25 * max(0.0, wind_speed)))
	return ExposureField(key=key, concentration=conc, background=bg, wind_speed=wind_speed,
						 wind_direction=wind_dir, n_ground=n_ground, n_model=n_model)


_cache: ExposureField | None = None
_lock = threading.Lock()


def current_field(net: RoadNetwork, snapshot: dict[str, Any]) -> ExposureField:
	global _cache
	key = f"{snapshot.get('fetched_at')}|{snapshot.get('mode')}|{len(snapshot.get('points', []))}"
	with _lock:
		if _cache is None or _cache.key != key:
			_cache = build_field(net, snapshot)
		return _cache
