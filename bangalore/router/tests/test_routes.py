import json
import os

os.environ["TOXICITY_LIVE_DATA"] = "0"  # never call external APIs from tests

from fastapi.testclient import TestClient

from router.api.main import app
from router.live_data import OFFLINE_PATH, get_service

KORAMANGALA = [12.9352, 77.6245]
MG_ROAD = [12.9756, 77.6050]


def _client() -> TestClient:
	snap = json.loads(OFFLINE_PATH.read_text())
	snap.update(fetched_at="2026-12-10T10:00:00+00:00", mode="live")
	get_service().set_snapshot(snap)
	return TestClient(app)


def test_health_endpoint() -> None:
	with _client() as client:
		res = client.get("/health")
		assert res.status_code == 200
		assert res.json()["status"] == "ok"
		assert res.json()["road_arcs"] > 100_000


def test_data_status_reports_provenance() -> None:
	with _client() as client:
		body = client.get("/data/status").json()
		assert body["fetched_at"] == "2026-12-10T10:00:00+00:00"
		assert body["sources"] and all("status" in s for s in body["sources"])


def test_route_and_audit_flow() -> None:
	with _client() as client:
		res = client.post("/route", json={"origin": KORAMANGALA, "destination": MG_ROAD, "mode": "jogger"})
		assert res.status_code == 200
		payload = res.json()
		assert payload["candidates"]
		assert payload["stable_corridor_id"] in {c["id"] for c in payload["candidates"]}
		first = payload["candidates"][0]
		assert first["distance_m"] > 1000 and first["travel_time_s"] > 0 and first["dose_ug"] > 0
		assert len(first["edge_toxicities"]) == len(first["route"]) - 1
		assert payload["data"]["fetched_at"] == "2026-12-10T10:00:00+00:00"

		audit = client.get(f"/audit/{payload['stake_hash']}").json()
		assert audit["valid"] is True
		assert audit["recomputed_hash"] == payload["stake_hash"]
		assert client.get("/audit/deadbeef").json()["valid"] is False


def test_route_defaults_to_requester_rank_one_without_load_simulation() -> None:
	with _client() as client:
		payload = client.post("/route", json={"origin": KORAMANGALA, "destination": MG_ROAD, "mode": "cyclist"}).json()
		recommended = [c for c in payload["candidates"] if c["recommended"]]
		assert len(recommended) == 1
		assert recommended[0]["preference_rank"] == 1
		assert payload["matching_applied"] is False


def test_route_outside_city_is_rejected() -> None:
	with _client() as client:
		res = client.post("/route", json={"origin": [12.30, 76.64], "destination": MG_ROAD, "mode": "jogger"})
		assert res.status_code == 422


def test_plume_and_network_layers() -> None:
	with _client() as client:
		plume = client.get("/plume").json()
		assert plume["edges"] and plume["stations"]
		assert plume["wake"]["geometry"]["type"] == "Polygon"
		net = client.get("/network/air").json()
		assert net["segments"] and len(net["segments"][0]) == 6
		assert client.get("/api/health").status_code == 200


def test_geocode_local_gazetteer() -> None:
	with _client() as client:
		results = client.get("/geocode", params={"q": "Indiranagar"}).json()["results"]
		assert results[0]["display_name"].startswith("Indiranagar")
