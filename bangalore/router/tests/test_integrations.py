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
