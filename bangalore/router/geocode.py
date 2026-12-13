"""Place search limited to Bengaluru.

With GOOGLE_MAPS_API_KEY in bangalore/.env, searches use Google Maps: Places API (New)
Autocomplete for suggestions, Place Details to resolve the chosen suggestion to
coordinates, and the Geocoding API to name a dropped pin or the user's GPS position.
Requests are restricted to the road-network box and go through the backend so the key
never ships in the web page or the APK. Routing still runs on the OSM road graph.

Without a key it falls back to the original behaviour: a built-in list of localities and landmarks answers common searches instantly and
offline (coordinates are approximate locality centres). Anything else goes to
OpenStreetMap Nominatim, bounded to the road-network box, through the backend so
the browser never calls a third-party service directly. Results are cached.
"""
from __future__ import annotations

import threading
import time
from functools import lru_cache
from typing import Any

import httpx

from router.live_data import USER_AGENT, _station_meta

GAZETTEER: list[tuple[str, float, float]] = [
	("MG Road", 12.9756, 77.6050), ("Brigade Road", 12.9719, 77.6073), ("Cubbon Park", 12.9763, 77.5929),
	("Vidhana Soudha", 12.9796, 77.5906), ("Lalbagh Botanical Garden", 12.9507, 77.5848),
	("Majestic (Kempegowda Bus Station)", 12.9767, 77.5713), ("KSR Bengaluru City Railway Station", 12.9781, 77.5695),
	("Koramangala", 12.9352, 77.6245), ("Indiranagar", 12.9719, 77.6412), ("Whitefield", 12.9698, 77.7500),
	("Electronic City", 12.8452, 77.6602), ("Jayanagar", 12.9250, 77.5938), ("JP Nagar", 12.9063, 77.5857),
	("BTM Layout", 12.9166, 77.6101), ("HSR Layout", 12.9121, 77.6446), ("Marathahalli", 12.9569, 77.7011),
	("Hebbal", 13.0358, 77.5970), ("Yelahanka", 13.1007, 77.5963), ("Malleshwaram", 13.0031, 77.5643),
	("Rajajinagar", 12.9910, 77.5525), ("Basavanagudi", 12.9422, 77.5755), ("Silk Board Junction", 12.9172, 77.6228),
	("Bellandur", 12.9260, 77.6762), ("Banashankari", 12.9255, 77.5468), ("Vijayanagar", 12.9719, 77.5374),
	("Peenya", 13.0285, 77.5197), ("Yeshwanthpur", 13.0237, 77.5500), ("RT Nagar", 13.0213, 77.5947),
	("Frazer Town", 12.9967, 77.6154), ("Ulsoor", 12.9817, 77.6286), ("Domlur", 12.9610, 77.6387),
	("KR Puram", 13.0076, 77.6950), ("Banaswadi", 13.0141, 77.6518), ("Kasturi Nagar", 13.0039, 77.6642),
	("Kengeri", 12.9077, 77.4828), ("Rajarajeshwari Nagar", 12.9274, 77.5155), ("Shivajinagar", 12.9857, 77.6057),
	("Sadashivanagar", 13.0068, 77.5813), ("Mekhri Circle", 13.0145, 77.5843), ("Manyata Tech Park", 13.0475, 77.6205),
	("Indian Institute of Science", 13.0219, 77.5671), ("Nagawara", 13.0410, 77.6247), ("Kalyan Nagar", 13.0280, 77.6400),
	("Hennur", 13.0345, 77.6385), ("Bommanahalli", 12.9030, 77.6240), ("Madiwala", 12.9226, 77.6174),
	("Wilson Garden", 12.9489, 77.5968), ("Richmond Town", 12.9636, 77.6017), ("Sanjaynagar", 13.0368, 77.5768),
	("Mathikere", 13.0330, 77.5630), ("Sarjapur Road", 12.9100, 77.6850), ("Bannerghatta Road", 12.8876, 77.5970),
	("Hosur Road", 12.8900, 77.6390), ("Old Airport Road", 12.9596, 77.6560), ("Outer Ring Road (Marathahalli Bridge)", 12.9560, 77.7010),
]

_cache: dict[str, tuple[float, list[dict[str, Any]]]] = {}
_lock = threading.Lock()
_last_call = 0.0


@lru_cache(maxsize=1)
def _entries() -> list[dict[str, Any]]:
	rows = [{"display_name": f"{n}, Bengaluru", "lat": lat, "lon": lon, "source": "gazetteer"} for n, lat, lon in GAZETTEER]
	for st in _station_meta():
		rows.append({"display_name": f"{st['name']} (air monitor)", "lat": st["lat"], "lon": st["lon"], "source": "stations"})
	return rows


def _local(query: str) -> list[dict[str, Any]]:
	q = query.lower().replace("bengaluru", "").replace("bangalore", "").strip(" ,")
	if not q:
		return []
	starts = [e for e in _entries() if e["display_name"].lower().startswith(q)]
	contains = [e for e in _entries() if q in e["display_name"].lower() and e not in starts]
	return (starts + contains)[:6]


def search(query: str, bbox: tuple[float, float, float, float]) -> list[dict[str, Any]]:
	global _last_call
	query = (query or "").strip()
	if len(query) < 2:
		return []
	local = _local(query)
	if len(local) >= 3 or len(query) < 3:
		return local
	key = query.lower()
	with _lock:
		hit = _cache.get(key)
		if hit and time.time() - hit[0] < 3600:
			return (local + hit[1])[:8]
		wait = 1.0 - (time.time() - _last_call)  # Nominatim policy: at most one request a second
		if wait > 0:
			time.sleep(wait)
		_last_call = time.time()
	lat0, lon0, lat1, lon1 = bbox
	remote: list[dict[str, Any]] = []
	try:
		r = httpx.get("https://nominatim.openstreetmap.org/search", timeout=8.0, headers={"User-Agent": USER_AGENT, "Accept-Language": "en"},
					  params={"q": query if "beng" in key or "bang" in key else f"{query}, Bengaluru", "format": "jsonv2",
							  "limit": 6, "viewbox": f"{lon0},{lat1},{lon1},{lat0}", "bounded": 1})
		r.raise_for_status()
		for item in r.json():
			remote.append({"display_name": item.get("display_name", query), "lat": float(item["lat"]), "lon": float(item["lon"]), "source": "nominatim"})
	except Exception:  # noqa: BLE001 - fall back on any failure
		remote = []
	with _lock:
		_cache[key] = (time.time(), remote)
	seen = set()
	out = []
	for e in local + remote:
		k = (round(e["lat"], 4), round(e["lon"], 4))
		if k not in seen:
			seen.add(k)
			out.append(e)
	return out[:8]


# ── Google Maps ────────────────────────────────────────────────────────────

PLACES = "https://places.googleapis.com/v1"
GEOCODE = "https://maps.googleapis.com/maps/api/geocode/json"
_g_transport: httpx.BaseTransport | None = None  # tests inject a MockTransport
_details_cache: dict[str, dict[str, Any]] = {}


class GoogleError(RuntimeError):
	pass


def google_key() -> str:
	from shared.config import get_settings
	return get_settings().google_maps_api_key


def _gclient() -> httpx.Client:
	return httpx.Client(timeout=8.0, transport=_g_transport)


def _check(r: httpx.Response) -> dict[str, Any]:
	if r.status_code >= 400:
		try:
			msg = r.json().get("error", {}).get("message", r.text[:200])
		except ValueError:
			msg = r.text[:200]
		raise GoogleError(f"Google Maps error {r.status_code}: {msg}")
	return r.json()


def google_autocomplete(query: str, bbox: tuple[float, float, float, float], session: str | None,
						near: tuple[float, float] | None = None) -> list[dict[str, Any]]:
	lat0, lon0, lat1, lon1 = bbox
	body: dict[str, Any] = {
		"input": query, "languageCode": "en", "includedRegionCodes": ["in"],
		"locationRestriction": {"rectangle": {"low": {"latitude": lat0, "longitude": lon0}, "high": {"latitude": lat1, "longitude": lon1}}},
	}
	if session:
		body["sessionToken"] = session
	if near:
		body["origin"] = {"latitude": near[0], "longitude": near[1]}
	with _gclient() as c:
		data = _check(c.post(f"{PLACES}/places:autocomplete", json=body, headers={"X-Goog-Api-Key": google_key()}))
	out = []
	for sug in data.get("suggestions", []):
		pp = sug.get("placePrediction")
		if not pp:
			continue
		fmt = pp.get("structuredFormat") or {}
		main = (fmt.get("mainText") or {}).get("text") or (pp.get("text") or {}).get("text", "")
		secondary = (fmt.get("secondaryText") or {}).get("text")
		out.append({"display_name": f"{main}, {secondary}" if secondary else main, "name": main, "secondary": secondary,
					"place_id": pp.get("placeId"), "lat": None, "lon": None, "source": "google",
					"distance_m": pp.get("distanceMeters")})
	return out[:8]


def google_place(place_id: str, session: str | None) -> dict[str, Any]:
	if place_id in _details_cache:
		return _details_cache[place_id]
	params = {"languageCode": "en"}
	if session:
		params["sessionToken"] = session
	with _gclient() as c:
		data = _check(c.get(f"{PLACES}/places/{place_id}", params=params,
							headers={"X-Goog-Api-Key": google_key(), "X-Goog-FieldMask": "id,displayName,formattedAddress,location"}))
	loc = data.get("location") or {}
	if "latitude" not in loc:
		raise GoogleError("Google returned no location for this place")
	name = (data.get("displayName") or {}).get("text") or data.get("formattedAddress") or place_id
	addr = data.get("formattedAddress")
	res = {"display_name": name if not addr or addr.startswith(name) else f"{name}, {addr}", "name": name,
		   "lat": float(loc["latitude"]), "lon": float(loc["longitude"]), "place_id": data.get("id", place_id), "source": "google"}
	_details_cache[place_id] = res
	return res


def google_reverse(lat: float, lon: float) -> dict[str, Any] | None:
	with _gclient() as c:
		data = _check(c.get(GEOCODE, params={"latlng": f"{lat},{lon}", "key": google_key(), "language": "en",
											   "result_type": "street_address|premise|point_of_interest|route|sublocality"}))
	if data.get("status") not in ("OK", "ZERO_RESULTS"):
		raise GoogleError(f"Google Geocoding: {data.get('status')} {data.get('error_message', '')}".strip())
	results = data.get("results") or []
	if not results:
		return None
	addr = results[0].get("formatted_address", "")
	short = ", ".join(addr.split(", ")[:2]) if addr else f"{lat:.5f}, {lon:.5f}"
	return {"display_name": short, "address": addr, "lat": lat, "lon": lon, "place_id": results[0].get("place_id"), "source": "google"}


def provider() -> str:
	return "google" if google_key() else "osm"
