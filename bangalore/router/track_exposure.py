"""PM2.5 exposure along a recorded GPS track (a finished trip or a Strava activity).

Each fix is matched to the nearest road segment of the Bengaluru graph (by segment
midpoint). Within MATCH_RADIUS_M the segment's concentration is used, including its
near-road increment; farther away (parks, lakes, campuses) only the background field
is used. Dose = sum of concentration x breathing rate (RMV) x time between fixes.
"""
from __future__ import annotations

from itertools import pairwise
from typing import Any

import numpy as np

from router.exposure import ExposureField
from router.geo import haversine_m, wgs84_to_utm
from router.road_network import RoadNetwork
from shared.physics_config import get_respiratory_minute_volume

MATCH_RADIUS_M = 60.0
MAX_GAP_S = 300.0  # a longer pause between fixes (GPS lost, stopped) is not counted as breathing on the road


def track_exposure(net: RoadNetwork, field: ExposureField, points: list[dict[str, Any]], mode: str) -> dict[str, Any]:
	"""points: [{lat, lon, t}] with t in epoch seconds, in time order."""
	pts = [p for p in points if p.get("lat") is not None and p.get("lon") is not None]
	if len(pts) < 2:
		raise ValueError("a track needs at least two points")
	lat = np.array([float(p["lat"]) for p in pts])
	lon = np.array([float(p["lon"]) for p in pts])
	t = np.array([float(p.get("t") or 0.0) for p in pts])
	x, y = wgs84_to_utm(lon, lat)
	dist, arc = net._mid_tree.query(np.column_stack([x, y]))
	near = dist <= MATCH_RADIUS_M
	conc = np.where(near, field.concentration[arc], field.background[arc])

	rmv = get_respiratory_minute_volume(mode)  # m3 per hour
	seg_conc = (conc[:-1] + conc[1:]) / 2.0
	dt = np.clip(np.diff(t), 0.0, None)
	dt = np.where(dt > MAX_GAP_S, 0.0, dt)
	seg_len = np.array([haversine_m(lat[i], lon[i], lat[i + 1], lon[i + 1]) for i in range(len(pts) - 1)])
	if dt.sum() <= 0:  # no timestamps: assume the mode's typical speed
		speed = {"jogger": 1.4, "walking": 1.4, "cyclist": 4.5, "cycling": 4.5}.get(mode, 8.0)
		dt = seg_len / speed
	dose = float(np.sum(seg_conc * rmv * dt / 3600.0))
	duration = float(dt.sum())
	mean = float(np.sum(seg_conc * dt) / duration) if duration > 0 else float(seg_conc.mean())

	# Down-sample the coloured line for display.
	step = max(1, len(pts) // 600)
	idx = list(range(0, len(pts), step))
	if idx[-1] != len(pts) - 1:
		idx.append(len(pts) - 1)
	segments = [[[float(lat[a]), float(lon[a])], [float(lat[b]), float(lon[b])], round(float(conc[a:b + 1].mean()), 1)]
				for a, b in pairwise(idx)]
	return {
		"mode": mode,
		"points": len(pts),
		"matched_share": round(float(near.mean()), 3),
		"distance_m": round(float(seg_len.sum()), 1),
		"duration_s": round(duration, 1),
		"mean_concentration_ug_m3": round(mean, 1),
		"max_concentration_ug_m3": round(float(conc.max()), 1),
		"time_above_limit_share": round(float(np.sum(dt[seg_conc > 60.0]) / duration), 3) if duration > 0 else 0.0,
		"dose_ug": round(dose, 2),
		"rmv_m3_per_h": rmv,
		"segments": segments,
	}
