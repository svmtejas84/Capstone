from datetime import UTC, datetime, timedelta

import httpx

from router import live_data
from router.live_data import LiveAirService, pm25_from_us_aqi


def _now_iso(hours_ago: float = 0.5) -> str:
	return (datetime.now(UTC) - timedelta(hours=hours_ago)).isoformat()


def _handler(request: httpx.Request) -> httpx.Response:
	url = str(request.url)
	if "air-quality-api.open-meteo.com" in url:
		cur = {"time": "2026-12-10T10:00", "pm2_5": 40.0, "pm10": 70.0, "nitrogen_dioxide": 20.0}
		return httpx.Response(200, json=[{"latitude": 12.9 + i * 0.01, "longitude": 77.6, "current": cur} for i in range(9)])
	if "api.open-meteo.com" in url:
		return httpx.Response(200, json={"current": {"time": "2026-12-10T10:00", "wind_speed_10m": 2.5, "wind_direction_10m": 270,
													 "temperature_2m": 24, "relative_humidity_2m": 60}})
	if "map/bounds" in url:
		return httpx.Response(200, json={"status": "ok", "data": [{"uid": 1, "lat": 12.97, "lon": 77.59}, {"uid": 2, "lat": 13.0, "lon": 77.6}]})
	if "/feed/@1/" in url:
		return httpx.Response(200, json={"status": "ok", "data": {"iaqi": {"pm25": {"v": 100}}, "time": {"iso": _now_iso()},
																	   "city": {"name": "Station A", "geo": [12.97, 77.59]}}})
	if "/feed/@2/" in url:  # stale reading must be ignored
		return httpx.Response(200, json={"status": "ok", "data": {"iaqi": {"pm25": {"v": 80}}, "time": {"iso": _now_iso(12)},
																	   "city": {"name": "Station B", "geo": [13.0, 77.6]}}})
	return httpx.Response(404)


def _service(monkeypatch, token: str = "") -> LiveAirService:
	real_client = httpx.Client
	monkeypatch.setattr(live_data.httpx, "Client", lambda **kw: real_client(transport=httpx.MockTransport(_handler), **kw))
	svc = LiveAirService(refresh_minutes=15)
	monkeypatch.setattr(svc.settings, "aqicn_token", token)
	monkeypatch.setattr(svc.settings, "openaq_api_key", "")
	return svc


def test_aqi_conversion_round_trips_breakpoints() -> None:
	assert pm25_from_us_aqi(50) == 12.0
	assert abs(pm25_from_us_aqi(100) - 35.4) < 1e-9


def test_refresh_records_provenance_and_ground_points(monkeypatch) -> None:
	snap = _service(monkeypatch, token="t").refresh()
	assert snap["mode"] == "live" and snap["fetched_at"]
	ground = [p for p in snap["points"] if p["kind"] == "ground"]
	assert [p["name"] for p in ground] == ["Station A"]          # stale Station B dropped
	assert abs(ground[0]["pm25"] - 35.4) < 0.1
	status = {s["id"]: s["status"] for s in snap["sources"]}
	assert status == {"openaq": "skipped", "waqi": "ok", "open-meteo-aq": "ok", "open-meteo-weather": "ok"}
	assert snap["weather"]["wind_speed_10m"] == 2.5


def test_keyless_refresh_is_model_only(monkeypatch) -> None:
	snap = _service(monkeypatch).refresh()
	assert snap["mode"] == "model-only"
	assert snap["notice"] and "OPENAQ_API_KEY" in snap["notice"]
	assert len(snap["points"]) == 9
