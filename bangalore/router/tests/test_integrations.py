import json
import os
import time

os.environ["TOXICITY_LIVE_DATA"] = "0"  # never call external APIs from tests

import httpx
import pytest
from fastapi.testclient import TestClient

from router import strava
from router.api.main import app
from router.live_data import OFFLINE_PATH, get_service
from shared.config import get_settings

KORAMANGALA = [12.9352, 77.6245]
MG_ROAD = [12.9756, 77.6050]


def _client() -> TestClient:
	snap = json.loads(OFFLINE_PATH.read_text())
	snap.update(fetched_at="2026-12-10T10:00:00+00:00", mode="live")
	get_service().set_snapshot(snap)
	return TestClient(app)


def _track(client: TestClient) -> list[dict]:
	route = client.post("/route", json={"origin": KORAMANGALA, "destination": MG_ROAD, "mode": "cyclist"}).json()
	pts = route["candidates"][0]["route"]
	t0 = 1_765_000_000
	return [{"lat": la, "lon": lo, "t": t0 + 4 * i} for i, (la, lo) in enumerate(pts)]


def test_track_exposure_matches_route_roads() -> None:
	with _client() as client:
		pts = _track(client)
		res = client.post("/exposure/track", json={"mode": "cyclist", "points": pts})
		assert res.status_code == 200
		body = res.json()
		assert body["matched_share"] > 0.95
		assert body["dose_ug"] > 0 and body["distance_m"] > 1000
		assert body["max_concentration_ug_m3"] >= body["mean_concentration_ug_m3"] > 0
		assert body["segments"]
		assert client.post("/exposure/track", json={"mode": "cyclist", "points": pts[:1]}).status_code == 422


@pytest.fixture
def strava_mock(monkeypatch):
	settings = get_settings()
	monkeypatch.setattr(settings, "strava_client_id", "123")
	monkeypatch.setattr(settings, "strava_client_secret", "shh")
	calls: list[httpx.Request] = []

	def handler(request: httpx.Request) -> httpx.Response:
		calls.append(request)
		path = request.url.path
		if path == "/oauth/token":
			form = dict(x.split("=", 1) for x in request.content.decode().split("&"))
			assert form["client_secret"] == "shh"
			return httpx.Response(200, json={"access_token": "A1", "refresh_token": "R1", "expires_at": time.time() + 3600,
											 "athlete": {"id": 7, "firstname": "Tejas", "lastname": "", "city": "Bengaluru"}})
		if path == "/api/v3/uploads" and request.method == "POST":
			assert request.headers["Authorization"] == "Bearer A1"
			assert b"<gpx" in request.content and b"<type>cycling</type>" in request.content
			return httpx.Response(201, json={"id": 99, "status": "Your activity is still being processed.", "activity_id": None})
		if path == "/api/v3/uploads/99":
			return httpx.Response(200, json={"id": 99, "status": "Your activity is ready.", "activity_id": 555})
		if path == "/api/v3/activities/555" and request.method == "PUT":
			return httpx.Response(200, json={"id": 555})
		if path == "/api/v3/athlete/activities":
			return httpx.Response(200, json=[{"id": 555, "name": "Morning ride", "sport_type": "Ride", "distance": 4200.0,
											  "moving_time": 900, "start_date": "2026-12-10T02:00:00Z", "map": {"summary_polyline": "x"}}])
		if path == "/api/v3/activities/555":
			return httpx.Response(200, json={"id": 555, "name": "Morning ride", "sport_type": "Ride", "start_date": "2026-12-10T02:00:00Z"})
		if path == "/api/v3/activities/555/streams":
			return httpx.Response(200, json={"latlng": {"data": [KORAMANGALA, [12.94, 77.62], [12.95, 77.615], MG_ROAD]},
											 "time": {"data": [0, 200, 400, 600]}})
		if path == "/oauth/deauthorize":
			return httpx.Response(200, json={})
		return httpx.Response(404, json={"message": "not mocked"})

	monkeypatch.setattr(strava, "_transport", httpx.MockTransport(handler))
	return calls


def test_strava_not_configured_is_explained(monkeypatch) -> None:
	monkeypatch.setattr(get_settings(), "strava_client_id", "")
	with _client() as client:
		assert client.get("/integrations/strava/status").json()["configured"] is False
		res = client.get("/api/integrations/strava/authorize", params={"redirect_uri": strava.MOBILE_REDIRECT, "mobile": True})
		assert res.status_code == 503 and "STRAVA_CLIENT_ID" in res.json()["detail"]


def test_strava_connect_upload_and_activity_exposure(strava_mock) -> None:
	with _client() as client:
		url = client.get("/api/integrations/strava/authorize", params={"redirect_uri": strava.MOBILE_REDIRECT, "mobile": True}).json()["url"]
		assert url.startswith("https://www.strava.com/oauth/mobile/authorize?") and "client_id=123" in url and "shh" not in url

		status = client.post("/api/integrations/strava/exchange", json={"code": "abc", "scope": strava.SCOPE}).json()
		assert status["connected"] is True and status["athlete"]["name"] == "Tejas"

		pts = _track(client)
		up = client.post("/api/integrations/strava/upload", json={"name": "Ride", "mode": "cyclist", "points": pts}).json()
		assert up["upload_id"] == 99 and up["sport_type"] == "Ride"
		done = client.get("/api/integrations/strava/uploads/99", params={"sport_type": "Ride"}).json()
		assert done["activity_id"] == 555 and done["url"].endswith("/555")

		acts = client.get("/api/integrations/strava/activities").json()["activities"]
		assert acts[0]["id"] == 555
		exp = client.get("/api/integrations/strava/activities/555/exposure").json()
		assert exp["activity"]["name"] == "Morning ride"
		assert exp["exposure"]["mode"] == "cyclist" and exp["exposure"]["dose_ug"] > 0

		car = client.post("/api/integrations/strava/upload", json={"name": "Drive", "mode": "car", "points": pts})
		assert car.status_code == 400

		assert client.post("/api/integrations/strava/disconnect").json()["connected"] is False


def test_strava_web_callback_redirects_to_settings(strava_mock) -> None:
	with _client() as client:
		res = client.get("/api/integrations/strava/callback", params={"code": "abc"}, follow_redirects=False)
		assert res.status_code in (302, 307) and res.headers["location"] == "/settings?strava=connected"
		res = client.get("/api/integrations/strava/callback", params={"error": "access_denied"}, follow_redirects=False)
		assert "strava=error" in res.headers["location"]


@pytest.fixture
def google_mock(monkeypatch):
	from router import geocode
	monkeypatch.setattr(get_settings(), "google_maps_api_key", "gkey")
	geocode._details_cache.clear()

	def handler(request: httpx.Request) -> httpx.Response:
		if request.url.path == "/v1/places:autocomplete":
			body = json.loads(request.content)
			assert request.headers["X-Goog-Api-Key"] == "gkey"
			assert body["locationRestriction"]["rectangle"]["low"]["latitude"] < 12.9 and body["sessionToken"] == "s1"
			return httpx.Response(200, json={"suggestions": [{"placePrediction": {"placeId": "PID1", "text": {"text": "Phoenix Marketcity, Whitefield Main Road"},
				"structuredFormat": {"mainText": {"text": "Phoenix Marketcity"}, "secondaryText": {"text": "Whitefield Main Road, Bengaluru"}}}}]})
		if request.url.path == "/v1/places/PID1":
			assert "location" in request.headers["X-Goog-FieldMask"]
			return httpx.Response(200, json={"id": "PID1", "displayName": {"text": "Phoenix Marketcity"},
											 "formattedAddress": "Whitefield Main Road, Mahadevapura, Bengaluru", "location": {"latitude": 12.9975, "longitude": 77.6969}})
		if request.url.path == "/v1/places/FAR":
			return httpx.Response(200, json={"id": "FAR", "displayName": {"text": "Mysuru Palace"}, "location": {"latitude": 12.3051, "longitude": 76.6551}})
		if request.url.path == "/maps/api/geocode/json":
			return httpx.Response(200, json={"status": "OK", "results": [{"formatted_address": "80 Feet Rd, Koramangala, Bengaluru, Karnataka 560034, India", "place_id": "R1"}]})
		return httpx.Response(404, json={"error": {"message": "not mocked"}})

	monkeypatch.setattr(geocode, "_g_transport", httpx.MockTransport(handler))


def test_google_place_search_resolve_and_reverse(google_mock) -> None:
	with _client() as client:
		body = client.get("/api/geocode", params={"q": "phoenix", "session": "s1"}).json()
		assert body["provider"] == "google"
		hit = body["results"][0]
		assert hit["place_id"] == "PID1" and hit["lat"] is None and hit["display_name"].startswith("Phoenix Marketcity")
		place = client.get("/api/geocode/place/PID1", params={"session": "s1"}).json()
		assert abs(place["lat"] - 12.9975) < 1e-6 and place["source"] == "google"
		assert client.get("/api/geocode/place/FAR").status_code == 422
		rev = client.get("/api/geocode/reverse", params={"lat": 12.935, "lon": 77.624}).json()
		assert rev["display_name"] == "80 Feet Rd, Koramangala"
		assert client.get("/api/meta").json()["place_search"] == "google"


def test_place_search_falls_back_without_google_key(monkeypatch) -> None:
	monkeypatch.setattr(get_settings(), "google_maps_api_key", "")
	with _client() as client:
		body = client.get("/api/geocode", params={"q": "Koramangala"}).json()
		assert body["provider"] == "osm" and body["results"][0]["lat"] is not None
		assert client.get("/api/geocode/place/PID1").status_code == 503
		assert client.get("/api/geocode/reverse", params={"lat": 12.9, "lon": 77.6}).json()["source"] == "coordinates"
