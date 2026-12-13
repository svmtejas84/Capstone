"""Strava connection for Fudge Routing (single-user research prototype).

The client secret stays on this backend: the web app and the Android app only ever
see the authorization URL and send back the one-time code. Tokens are kept in
data/live/strava_tokens.json and refreshed when they expire.

Strava API app settings: Authorization Callback Domain = ``fudgerouting``. The Android
app signs in through ``fudgerouting://fudgerouting/strava``; the web app uses
http://127.0.0.1 or localhost, which Strava always allows.
"""
from __future__ import annotations

import json
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from xml.sax.saxutils import escape

import httpx

from shared.config import get_settings

ROOT = Path(__file__).resolve().parents[1]
TOKEN_PATH = ROOT / "data" / "live" / "strava_tokens.json"
API = "https://www.strava.com/api/v3"
OAUTH = "https://www.strava.com/oauth"
SCOPE = "read,activity:read_all,activity:write"
MOBILE_REDIRECT = "fudgerouting://fudgerouting/strava"

# Fudge Routing mode -> Strava sport type and the GPX <type> Strava reads on upload.
SPORT = {"jogger": ("Run", "running"), "cyclist": ("Ride", "cycling"), "walk": ("Walk", "walking")}
# Strava sport type -> Fudge Routing breathing-rate mode.
MODE_FOR_SPORT = {"Ride": "cyclist", "VirtualRide": "cyclist", "EBikeRide": "cyclist", "GravelRide": "cyclist",
				  "MountainBikeRide": "cyclist", "Run": "jogger", "TrailRun": "jogger", "Walk": "jogger", "Hike": "jogger"}

_lock = threading.Lock()
_transport: httpx.BaseTransport | None = None  # tests inject a MockTransport


class StravaError(RuntimeError):
	def __init__(self, message: str, status: int = 400):
		super().__init__(message)
		self.status = status


def _client() -> httpx.Client:
	return httpx.Client(timeout=20.0, transport=_transport, headers={"User-Agent": "fudge-routing/1.0"})


def configured() -> bool:
	s = get_settings()
	return bool(s.strava_client_id and s.strava_client_secret)


def _load() -> dict[str, Any] | None:
	try:
		return json.loads(TOKEN_PATH.read_text())
	except (OSError, ValueError):
		return None


def _save(tokens: dict[str, Any] | None) -> None:
	TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
	if tokens is None:
		TOKEN_PATH.unlink(missing_ok=True)
	else:
		TOKEN_PATH.write_text(json.dumps(tokens, indent=1))


def status() -> dict[str, Any]:
	tokens = _load()
	athlete = (tokens or {}).get("athlete") or {}
	return {
		"configured": configured(),
		"connected": bool(tokens),
		"athlete": {"id": athlete.get("id"), "name": " ".join(x for x in (athlete.get("firstname"), athlete.get("lastname")) if x) or None,
					"city": athlete.get("city"), "profile": athlete.get("profile_medium")} if tokens else None,
		"scope": (tokens or {}).get("scope"),
		"mobile_redirect": MOBILE_REDIRECT,
	}


def authorize_url(redirect_uri: str, mobile: bool, state: str = "fudge") -> str:
	if not configured():
		raise StravaError("Strava is not set up on the server: add STRAVA_CLIENT_ID and STRAVA_CLIENT_SECRET to bangalore/.env", 503)
	query = urlencode({"client_id": get_settings().strava_client_id, "redirect_uri": redirect_uri, "response_type": "code",
					   "approval_prompt": "auto", "scope": SCOPE, "state": state})
	return f"{OAUTH}/{'mobile/authorize' if mobile else 'authorize'}?{query}"


def exchange(code: str, scope: str | None = None) -> dict[str, Any]:
	if not configured():
		raise StravaError("Strava is not set up on the server", 503)
	s = get_settings()
	with _client() as c:
		r = c.post(f"{OAUTH}/token", data={"client_id": s.strava_client_id, "client_secret": s.strava_client_secret,
											 "code": code, "grant_type": "authorization_code"})
	if r.status_code != 200:
		raise StravaError(f"Strava refused the sign-in ({r.status_code}): {r.text[:200]}", 502)
	body = r.json()
	tokens = {k: body.get(k) for k in ("access_token", "refresh_token", "expires_at", "athlete")}
	tokens["scope"] = scope
	with _lock:
		_save(tokens)
	return status()


def _access_token() -> str:
	with _lock:
		tokens = _load()
		if not tokens:
			raise StravaError("Strava is not connected", 401)
		if float(tokens.get("expires_at") or 0) > time.time() + 60:
			return str(tokens["access_token"])
		s = get_settings()
		with _client() as c:
			r = c.post(f"{OAUTH}/token", data={"client_id": s.strava_client_id, "client_secret": s.strava_client_secret,
												 "grant_type": "refresh_token", "refresh_token": tokens.get("refresh_token")})
		if r.status_code != 200:
			raise StravaError("Strava sign-in expired; connect again", 401)
		body = r.json()
		tokens.update({k: body[k] for k in ("access_token", "refresh_token", "expires_at") if k in body})
		_save(tokens)
		return str(tokens["access_token"])


def _api(method: str, path: str, **kwargs: Any) -> Any:
	token = _access_token()
	with _client() as c:
		r = c.request(method, f"{API}{path}", headers={"Authorization": f"Bearer {token}"}, **kwargs)
	if r.status_code == 401:
		raise StravaError("Strava rejected the token; connect again", 401)
	if r.status_code == 429:
		raise StravaError("Strava rate limit reached; try again in 15 minutes", 429)
	if r.status_code >= 400:
		raise StravaError(f"Strava error {r.status_code}: {r.text[:200]}", 502)
	return r.json() if r.content else None


def disconnect() -> dict[str, Any]:
	tokens = _load()
	if tokens:
		try:
			with _client() as c:
				c.post(f"{OAUTH}/deauthorize", data={"access_token": tokens.get("access_token")})
		except httpx.HTTPError:
			pass  # forget the tokens locally even if Strava is unreachable
	with _lock:
		_save(None)
	return status()


def gpx(name: str, gpx_type: str, points: list[dict[str, Any]]) -> str:
	rows = []
	for p in points:
		t = datetime.fromtimestamp(float(p["t"]), UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
		ele = f"<ele>{float(p['alt']):.1f}</ele>" if p.get("alt") is not None else ""
		rows.append(f'<trkpt lat="{float(p["lat"]):.7f}" lon="{float(p["lon"]):.7f}">{ele}<time>{t}</time></trkpt>')
	return ('<?xml version="1.0" encoding="UTF-8"?>\n'
			'<gpx version="1.1" creator="Fudge Routing" xmlns="http://www.topografix.com/GPX/1/1">'
			f"<trk><name>{escape(name)}</name><type>{gpx_type}</type><trkseg>{''.join(rows)}</trkseg></trk></gpx>")


def upload(name: str, description: str, mode: str, points: list[dict[str, Any]], commute: bool = True) -> dict[str, Any]:
	if mode not in SPORT:
		raise StravaError("Strava takes walks, runs and rides; motor trips are not uploaded", 400)
	if len(points) < 2:
		raise StravaError("the trip has too few GPS points to upload", 400)
	sport, gpx_type = SPORT[mode]
	body = gpx(name, gpx_type, points)
	ext_id = f"fudge-{int(float(points[0]['t']))}-{len(points)}"
	res = _api("POST", "/uploads", data={"name": name, "description": description, "data_type": "gpx",
										   "commute": "1" if commute else "0", "external_id": ext_id},
			   files={"file": (f"{ext_id}.gpx", body.encode(), "application/gpx+xml")})
	return {"upload_id": res.get("id"), "status": res.get("status"), "error": res.get("error"),
			"activity_id": res.get("activity_id"), "sport_type": sport}


def upload_status(upload_id: int, sport_type: str | None = None) -> dict[str, Any]:
	res = _api("GET", f"/uploads/{int(upload_id)}")
	out = {"upload_id": res.get("id"), "status": res.get("status"), "error": res.get("error"), "activity_id": res.get("activity_id")}
	if out["activity_id"] and sport_type:
		try:
			_api("PUT", f"/activities/{int(out['activity_id'])}", json={"sport_type": sport_type})
		except StravaError:
			pass  # the activity exists either way; the sport type is a nicety
	if out["activity_id"]:
		out["url"] = f"https://www.strava.com/activities/{out['activity_id']}"
	return out


def activities(per_page: int = 10) -> list[dict[str, Any]]:
	rows = _api("GET", "/athlete/activities", params={"per_page": max(1, min(per_page, 30))}) or []
	return [{"id": a.get("id"), "name": a.get("name"), "sport_type": a.get("sport_type") or a.get("type"),
			 "start_date": a.get("start_date"), "distance_m": a.get("distance"), "moving_time_s": a.get("moving_time"),
			 "has_map": bool((a.get("map") or {}).get("summary_polyline")),
			 "start_latlng": a.get("start_latlng"), "url": f"https://www.strava.com/activities/{a.get('id')}"} for a in rows]


def activity_track(activity_id: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
	act = _api("GET", f"/activities/{int(activity_id)}")
	streams = _api("GET", f"/activities/{int(activity_id)}/streams", params={"keys": "latlng,time,altitude", "key_by_type": "true"}) or {}
	latlng = (streams.get("latlng") or {}).get("data") or []
	times = (streams.get("time") or {}).get("data") or []
	if not latlng:
		raise StravaError("this activity has no GPS track", 422)
	start = datetime.fromisoformat(str(act.get("start_date"))).timestamp() if act.get("start_date") else 0.0
	pts = [{"lat": ll[0], "lon": ll[1], "t": start + (times[i] if i < len(times) else i)} for i, ll in enumerate(latlng)]
	meta = {"id": act.get("id"), "name": act.get("name"), "sport_type": act.get("sport_type") or act.get("type"),
			"start_date": act.get("start_date"), "url": f"https://www.strava.com/activities/{act.get('id')}"}
	return meta, pts
