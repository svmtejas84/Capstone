"""Exposure-aware route planning and commuter allocation for Bengaluru.

For one origin/destination and travel mode:

1. Inhaled dose on each arc = PM2.5 (ug/m3) x minute ventilation (m3/h, by mode,
   raised on climbs) x time on the arc (h), with slope-aware speeds for walkers and
   cyclists and congested road-class speeds for motor vehicles.
2. Candidate routes: the lowest-dose path, the fastest path, a balanced path that
   blends the two with the mode's alpha, and penalised alternatives until there are
   three distinct routes (an arc already used by a candidate costs 1.5x).
3. The requester ranks candidates by the matcher's dose/distance score. With no
   commuter cohort the top-ranked route is recommended. With a cohort
   (commuter_counts), routes and every shared directed arc get road-class capacities
   and the deferred-acceptance allocator in matcher/edge_capacity_da.py assigns
   commuters; the requester's assignment is the recommendation.
"""
from __future__ import annotations

import hashlib
import json
import time
from itertools import pairwise
from typing import Any

import numpy as np

from matcher.commuter_model import MODE_ALPHA, Commuter
from matcher.commuter_model import build_preference_list as commuter_prefs
from matcher.edge_capacity_da import allocate_shared_edges
from matcher.road_capacity import route_capacity
from matcher.segment_model import Segment
from matcher.segment_model import build_preference_list as segment_prefs
from router.exposure import ExposureField
from router.road_network import RoadNetwork
from shared.physics_config import get_respiratory_minute_volume

HIGH_PM25 = 60.0  # India NAAQS 24-hour PM2.5 limit, ug/m3
MAX_SNAP_M = 1500.0
ALT_PENALTY = 1.5


class RoutingError(ValueError):
	pass


def _id_min_for_mode(mode: str) -> float:
	return {"jogger": 1.8, "cyclist": 2.4}.get(mode, 3.0)


def build_cohort(requester: Commuter, counts: dict[str, int] | None) -> list[Commuter]:
	if counts is None:
		return [requester]
	counts = {m: max(0, int(counts.get(m, 0))) for m in MODE_ALPHA}
	counts[requester.mode] = max(1, counts[requester.mode])
	cohort = [requester]
	idx = 0
	for mode, count in counts.items():
		for _ in range(count - (1 if mode == requester.mode else 0)):
			idx += 1
			cohort.append(Commuter(id=f"sim_{idx}", mode=mode, id_min=_id_min_for_mode(mode),
								   distance_tolerance_m=6800.0 + (idx % 40) * 350.0))
	return cohort


def _overlap(a: set[int], b: set[int]) -> float:
	return len(a & b) / max(1, min(len(a), len(b)))


def plan(net: RoadNetwork, field: ExposureField, origin: tuple[float, float], destination: tuple[float, float],
		 mode: str, commuter_counts: dict[str, int] | None = None) -> dict[str, Any]:
	t0 = time.perf_counter()
	w = net.mode_weights(mode)
	src, d_src = net.nearest_node(origin[0], origin[1], w.allowed)
	dst, d_dst = net.nearest_node(destination[0], destination[1], w.allowed)
	if d_src > MAX_SNAP_M or d_dst > MAX_SNAP_M:
		raise RoutingError("Origin or destination is outside the Bengaluru road network (more than 1.5 km from a road).")
	if src == dst:
		raise RoutingError("Origin and destination snap to the same street corner. Pick points further apart.")

	rmv = get_respiratory_minute_volume(mode)  # m3/h
	dose = field.concentration * rmv * w.ventilation * (w.time_s / 3600.0)  # ug per arc
	alpha = MODE_ALPHA.get(mode, 0.5)
	blend = alpha * dose / max(1e-12, float(np.mean(dose[w.allowed]))) + (1 - alpha) * w.time_s / max(1e-12, float(np.mean(w.time_s[w.allowed])))

	found: list[tuple[str, list[int]]] = []
	arc_sets: list[set[int]] = []

	def add(label: str, cost: np.ndarray) -> bool:
		path = net.shortest_path(cost, w.allowed, src, dst)
		if path is None:
			return False
		arcs = net.path_edges(path)
		s = set(arcs)
		if any(_overlap(s, other) > 0.9 for other in arc_sets):
			return False
		found.append((label, path))
		arc_sets.append(s)
		return True

	if not add("Cleanest air", dose):
		raise RoutingError("No route connects these points for this travel mode.")
	add("Fastest", w.time_s)
	add("Balanced", blend)
	penalised = dose.copy()
	for _ in range(4):
		if len(found) >= 3:
			break
		for s in arc_sets:
			idx = np.fromiter(s, dtype=np.int64)
			penalised[idx] *= ALT_PENALTY
		add("Alternative", penalised)

	route_ids = [f"route_{i}" for i in range(len(found))]
	metrics: dict[str, dict[str, Any]] = {}
	route_edges_nodes: dict[str, list[tuple[int, int]]] = {}
	for rid, (label, path) in zip(route_ids, found):
		arcs = np.array(net.path_edges(path), dtype=np.int64)
		t = w.time_s[arcs]
		c = field.concentration[arcs]
		elev = net.elevation[np.array(path)].astype(float)
		metrics[rid] = {
			"label": label, "path": path, "arcs": arcs,
			"distance_m": float(net.length[arcs].sum()), "travel_time_s": float(t.sum()),
			"dose_ug": float(dose[arcs].sum()),
			"mean_concentration": float((c * t).sum() / max(1e-9, t.sum())),
			"max_concentration": float(c.max()),
			"high_share": float(t[c > HIGH_PM25].sum() / max(1e-9, t.sum())),
			"elevation_gain_m": float(np.clip(np.diff(elev), 0, None).sum()) if len(elev) > 1 else 0.0,
			"edge_toxicities": [round(float(v), 2) for v in c],
		}
		route_edges_nodes[rid] = [(int(a), int(b)) for a, b in pairwise(path)]

	route_dose = {rid: m["dose_ug"] for rid, m in metrics.items()}
	route_dist = {rid: m["distance_m"] for rid, m in metrics.items()}
	requester = Commuter(id="requester", mode=mode, id_min=2.0, distance_tolerance_m=8000.0)
	cohort = build_cohort(requester, commuter_counts)
	prefs = {c.id: commuter_prefs(c, route_ids, route_dose=route_dose, route_distance_m=route_dist) for c in cohort}

	def attrs(arc: int) -> dict[str, object]:
		return {"highway": net.categories[int(net.highway[arc])]}

	route_caps = {rid: route_capacity([attrs(a) for a in m["arcs"]], travel_time_s=m["travel_time_s"]) for rid, m in metrics.items()}
	allocation: dict[str, str | None]
	assigned_counts: dict[str, dict[str, int]] = {rid: {} for rid in route_ids}
	if commuter_counts is None:
		allocation = {"requester": prefs["requester"][0]}
	else:
		edge_caps: dict[tuple[int, int], int] = {}
		for rid, m in metrics.items():
			for arc, pair in zip(m["arcs"], route_edges_nodes[rid]):
				edge_caps[pair] = route_capacity([attrs(arc)], travel_time_s=float(w.time_s[arc]))
		seg_prefs = {rid: segment_prefs(Segment(id=rid, cedge_mean=route_dose[rid], capacity=route_caps[rid]), cohort) for rid in route_ids}
		allocation = allocate_shared_edges([c.id for c in cohort], prefs, route_edges_nodes, route_caps, edge_caps, seg_prefs)
		by_id = {c.id: c for c in cohort}
		for cid, rid in allocation.items():
			if rid is not None:
				mode_c = by_id[cid].mode
				assigned_counts[rid][mode_c] = assigned_counts[rid].get(mode_c, 0) + 1

	chosen = allocation.get("requester")
	scores = _score_explanations(route_ids, route_dose, route_dist, mode, requester.distance_tolerance_m)
	fastest = next((m for m in metrics.values() if m["label"] == "Fastest"), None)
	candidates = []
	for rid in route_ids:
		m = metrics[rid]
		coords = [(round(float(net.lat[n]), 6), round(float(net.lon[n]), 6)) for n in m["path"]]
		candidates.append({
			"id": rid, "label": m["label"], "route": coords, "node_ids": [int(net.osmid[n]) for n in m["path"]],
			"edge_toxicities": m["edge_toxicities"],
			"distance_m": round(m["distance_m"], 1), "travel_time_s": round(m["travel_time_s"], 1),
			"mean_concentration_ug_m3": round(m["mean_concentration"], 2),
			"max_concentration_ug_m3": round(m["max_concentration"], 2),
			"dose_ug": round(m["dose_ug"], 3),
			"dose_vs_fastest_pct": round(100.0 * (m["dose_ug"] / fastest["dose_ug"] - 1.0), 1) if fastest and fastest["dose_ug"] > 0 else None,
			"time_above_limit_share": round(m["high_share"], 3),
			"elevation_gain_m": round(m["elevation_gain_m"], 1),
			"capacity": route_caps[rid],
			"assigned": assigned_counts[rid],
			"preference_rank": prefs["requester"].index(rid) + 1,
			"recommended": rid == chosen,
			"explanation": {"route_score": scores[rid], "neural_model": None},
		})
	candidates.sort(key=lambda c: c["preference_rank"])
	chosen_coords = next((c["route"] for c in candidates if c["id"] == chosen), [])
	unassigned = sum(1 for v in allocation.values() if v is None)
	return {
		"route": chosen_coords,
		"total_cost_w": round(route_dose.get(chosen, 0.0), 6) if chosen else 0.0,
		"stable_corridor_id": chosen or "UNASSIGNED",
		"matching_applied": commuter_counts is not None,
		"simulated_commuter_counts": {m: sum(c.mode == m for c in cohort) for m in MODE_ALPHA},
		"route_capacities": route_caps,
		"unassigned_commuters": unassigned,
		"candidates": candidates,
		"snap_distance_m": {"origin": round(d_src, 1), "destination": round(d_dst, 1)},
		"compute_ms": round((time.perf_counter() - t0) * 1000.0, 1),
	}


def _score_explanations(route_ids, route_dose, route_dist, mode, tolerance) -> dict[str, dict[str, float]]:
	alpha = MODE_ALPHA.get(mode, 0.5)
	max_dose = max(route_dose.values()) or 1.0
	nd = {r: route_dose[r] / max_dose for r in route_ids}
	dr = {r: route_dist[r] / tolerance for r in route_ids}
	mnd = sum(nd.values()) / len(route_ids)
	mdr = sum(dr.values()) / len(route_ids)
	base = alpha * mnd + (1 - alpha) * mdr
	out = {}
	for r in route_ids:
		dc = alpha * (nd[r] - mnd)
		xc = (1 - alpha) * (dr[r] - mdr)
		out[r] = {"base_score": round(base, 9), "dose_contribution": round(dc, 9),
				  "distance_contribution": round(xc, 9), "final_score": round(base + dc + xc, 9)}
	return out


def env_seed(snapshot: dict[str, Any]) -> str:
	"""Fingerprint of the air data a route was planned on (goes into the audit record)."""
	pts = sorted((p.get("id"), p.get("pm25"), p.get("observed_at")) for p in snapshot.get("points", []))
	digest = hashlib.sha256(json.dumps(pts, default=str).encode()).hexdigest()[:16]
	return f"fetched_at={snapshot.get('fetched_at')};mode={snapshot.get('mode')};points={digest}"
