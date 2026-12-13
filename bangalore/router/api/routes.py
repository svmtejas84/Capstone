"""HTTP API for the Bengaluru toxicity-aware navigation app.

  GET  /health            service, road graph and data status
  GET  /meta              city bounds, modes, exposure-model description
  GET  /data/status       where the air data came from and when it was fetched
  POST /data/refresh      fetch now instead of waiting for the next cycle
  GET  /plume             station readings, sampled street concentrations, downwind zone
  GET  /network/air       road segments coloured by PM2.5 (major roads, or every street in a bbox)
  POST /route             exposure-aware candidates, recommendation, optional cohort allocation
  GET  /audit/{hash}      re-hash and verify a route's audit record
  GET  /audit             most recent audit records
  GET  /geocode?q=        place search inside Bengaluru (Google Maps when a key is set)
  GET  /geocode/place/{id} coordinates of a Google place suggestion
  GET  /geocode/reverse    name a point (dropped pin, GPS position)
"""
from __future__ import annotations

import math
from typing import Any

import httpx
import numpy as np
from fastapi import APIRouter, HTTPException, Query

from router import geocode as geo_search
from router.api.dependencies import live_service, network, redis_store
from router.exposure import current_field
from router.geo import destination_point
from router.routing_engine import RoutingError, env_seed, plan
from router.stake_audit import create_audit, recent_audits, verify_audit
from shared.schemas import RouteRequest, RouteResponse

router = APIRouter()

MAJOR_CLASSES = {"motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link",
				 "secondary", "secondary_link", "tertiary", "tertiary_link"}
MAX_COHORT = 400


def data_status() -> dict[str, Any]:
	snap = live_service().snapshot()
	return {
		"mode": snap.get("mode"),
		"fetched_at": snap.get("fetched_at"),
		"last_attempt_at": snap.get("last_attempt_at"),
		"next_refresh_at": snap.get("next_refresh_at"),
		"refresh_minutes": snap.get("refresh_minutes"),
		"notice": snap.get("notice"),
		"city_pm25": snap.get("city_pm25"),
		"weather": snap.get("weather"),
		"sources": snap.get("sources", []),
		"ground_points": sum(1 for p in snap.get("points", []) if p.get("kind") == "ground"),
		"model_points": sum(1 for p in snap.get("points", []) if p.get("kind") != "ground"),
	}


@router.get("/health")
def health() -> dict[str, Any]:
	net = network()
	status = data_status()
	return {"status": "ok", "city": "Bengaluru", "road_nodes": net.n_nodes, "road_arcs": net.n_edges,
			"data_mode": status["mode"], "data_fetched_at": status["fetched_at"]}


@router.get("/meta")
def meta() -> dict[str, Any]:
	net = network()
	lat0, lon0, lat1, lon1 = net.bbox()
	field = current_field(net, live_service().snapshot())
	return {
		"city": "Bengaluru",
		"bbox": [lat0, lon0, lat1, lon1],
		"center": [12.9716, 77.5946],
		"modes": ["jogger", "cyclist", "two_wheeler", "car"],
		"road_network": {"nodes": net.n_nodes, "arcs": net.n_edges, "source": "OpenStreetMap drive network (research graph tensor)",
						 "one_way": net.oneway_source},
		"exposure_model": field.describe(),
		"high_pm25_threshold": 60.0,
		"place_search": geo_search.provider(),
	}


@router.get("/data/status")
def get_data_status() -> dict[str, Any]:
	return data_status()


@router.post("/data/refresh")
def refresh_data() -> dict[str, Any]:
	live_service().refresh()
	return data_status()


@router.get("/data/history")
def data_history() -> dict[str, Any]:
	return {"history": live_service().history()}


def _wake(snapshot: dict[str, Any]) -> dict[str, Any] | None:
	"""Downwind zone of the most polluted ground monitor over a 10-minute horizon."""
	ground = [p for p in snapshot.get("points", []) if p.get("kind") == "ground" and p.get("pm25") is not None]
	weather = snapshot.get("weather") or {}
	if not ground or weather.get("wind_direction_10m") is None:
		return None
	src = max(ground, key=lambda p: p["pm25"])
	speed = float(weather.get("wind_speed_10m") or 0.0)
	downwind = (float(weather["wind_direction_10m"]) + 180.0) % 360.0
	reach = min(6000.0, max(800.0, speed * 600.0))
	half = 22.0 if speed >= 1.5 else 40.0
	ring = [[src["lon"], src["lat"]]]
	for k in range(9):
		lat, lon = destination_point(src["lat"], src["lon"], downwind - half + 2 * half * k / 8, reach)
		ring.append([lon, lat])
	ring.append([src["lon"], src["lat"]])
	return {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [ring]},
			"properties": {"label": f"Downwind of {src['name']}", "source_pm25": src["pm25"], "horizon_minutes": 10,
						   "bearing_deg": round(downwind, 1), "reach_m": round(reach), "wind_speed_ms": speed}}


@router.get("/plume")
def plume() -> dict[str, Any]:
	net = network()
	snap = live_service().snapshot()
	field = current_field(net, snap)
	names = net.highway_name
	major = np.flatnonzero(np.isin(names, list(MAJOR_CLASSES)) & (net.u < net.v))
	idx = major[:: max(1, len(major) // 4000)]
	edges = [{"u": int(net.osmid[net.u[i]]), "v": int(net.osmid[net.v[i]]), "k": 0, "lat": round(float(net.mid_lat[i]), 5),
			  "lon": round(float(net.mid_lon[i]), 5), "toxicity": round(float(field.concentration[i]), 2)} for i in idx]
	return {"timestamp": snap.get("fetched_at"), "edges": edges, "stations": snap.get("points", []),
			"wake": _wake(snap), "data": data_status(), "model": field.describe()}


@router.get("/network/air")
def network_air(bbox: str | None = Query(None, description="lat0,lon0,lat1,lon1 to include every street in view"),
				limit: int = Query(60000, ge=1000, le=150000)) -> dict[str, Any]:
	net = network()
	field = current_field(net, live_service().snapshot())
	names = net.highway_name
	keep = net.u < net.v  # one segment per street, not per direction
	if bbox:
		try:
			a, b, c, d = (float(x) for x in bbox.split(","))
		except ValueError as exc:
			raise HTTPException(400, "bbox must be lat0,lon0,lat1,lon1") from exc
		keep &= (net.mid_lat >= min(a, c)) & (net.mid_lat <= max(a, c)) & (net.mid_lon >= min(b, d)) & (net.mid_lon <= max(b, d))
	else:
		keep &= np.isin(names, list(MAJOR_CLASSES))
	idx = np.flatnonzero(keep)
	truncated = len(idx) > limit
	if truncated:  # keep the biggest roads when the view holds too many streets
		order = np.argsort(np.array([0 if n in MAJOR_CLASSES else 1 for n in net.categories])[net.highway[idx]], kind="stable")
		idx = idx[order[:limit]]
	u, v = net.u[idx], net.v[idx]
	seg = np.column_stack([np.round(net.lat[u], 5), np.round(net.lon[u], 5), np.round(net.lat[v], 5), np.round(net.lon[v], 5),
						   np.round(field.concentration[idx], 1), net.highway[idx]])
	return {"classes": net.categories, "fields": ["lat1", "lon1", "lat2", "lon2", "pm25", "class"],
			"segments": seg.tolist(), "truncated": truncated, "fetched_at": field.key.split("|")[0]}


@router.post("/route", response_model=RouteResponse)
def route(req: RouteRequest) -> dict[str, Any]:
	net = network()
	snap = live_service().snapshot()
	field = current_field(net, snap)
	counts = req.commuter_counts
	if counts is not None:
		total = sum(max(0, int(v)) for v in counts.values())
		if total > MAX_COHORT:
			scale = MAX_COHORT / total
			counts = {k: math.floor(max(0, int(v)) * scale) for k, v in counts.items()}
	try:
		result = plan(net, field, tuple(req.origin), tuple(req.destination), req.mode, counts)
	except RoutingError as exc:
		raise HTTPException(status_code=422, detail=str(exc)) from exc

	chosen = next((c for c in result["candidates"] if c["recommended"]), None)
	stake_hash, _ = create_audit(
		result["route"], env_seed=env_seed(snap), store=redis_store(),
		meta={"mode": req.mode, "label": chosen["label"] if chosen else None, "dose_ug": chosen["dose_ug"] if chosen else None,
			  "origin": list(req.origin), "destination": list(req.destination), "data_fetched_at": snap.get("fetched_at"),
			  "data_mode": snap.get("mode"), "model": field.describe()["name"], "commuter_counts": counts},
	)
	result["stake_hash"] = stake_hash
	result["data"] = data_status()
	result["model"] = field.describe()
	if counts is not None and counts != req.commuter_counts:
		result["cohort_note"] = f"Cohort scaled down to at most {MAX_COHORT} commuters to keep allocation interactive."
	return result


@router.get("/audit/{stake_hash}")
def audit(stake_hash: str) -> dict[str, Any]:
	return verify_audit(stake_hash, store=redis_store())


@router.get("/audit")
def audit_list(limit: int = Query(20, ge=1, le=200)) -> dict[str, Any]:
	return {"records": recent_audits(limit)}


@router.get("/geocode")
def geocode(q: str = Query(..., min_length=1), session: str | None = None,
			lat: float | None = None, lon: float | None = None) -> dict[str, Any]:
	bbox = network().bbox()
	if geo_search.google_key():
		try:
			near = (lat, lon) if lat is not None and lon is not None else None
			return {"results": geo_search.google_autocomplete(q, bbox, session, near), "provider": "google"}
		except (geo_search.GoogleError, httpx.HTTPError) as exc:
			# Keep search usable if the key is misconfigured or Google is unreachable, and say why.
			return {"results": geo_search.search(q, bbox), "provider": "osm", "notice": str(exc)}
	return {"results": geo_search.search(q, bbox), "provider": "osm"}


@router.get("/geocode/place/{place_id}")
def geocode_place(place_id: str, session: str | None = None) -> dict[str, Any]:
	if not geo_search.google_key():
		raise HTTPException(status_code=503, detail="GOOGLE_MAPS_API_KEY is not set")
	try:
		place = geo_search.google_place(place_id, session)
	except (geo_search.GoogleError, httpx.HTTPError) as exc:
		raise HTTPException(status_code=502, detail=str(exc)) from exc
	lat0, lon0, lat1, lon1 = network().bbox()
	if not (lat0 <= place["lat"] <= lat1 and lon0 <= place["lon"] <= lon1):
		raise HTTPException(status_code=422, detail="That place is outside the Bengaluru road network.")
	return place


@router.get("/geocode/reverse")
def geocode_reverse(lat: float, lon: float) -> dict[str, Any]:
	fallback = {"display_name": f"{lat:.5f}, {lon:.5f}", "lat": lat, "lon": lon, "source": "coordinates"}
	if not geo_search.google_key():
		return fallback
	try:
		return geo_search.google_reverse(lat, lon) or fallback
	except (geo_search.GoogleError, httpx.HTTPError):
		return fallback
