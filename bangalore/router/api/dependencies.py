"""Process-wide singletons for the API: road network, live air feed, optional Redis."""
from __future__ import annotations

from router.live_data import LiveAirService, get_service
from router.road_network import RoadNetwork, load_network
from shared.redis_client import RedisStore

_store: RedisStore | None = None


def init_store(start_live: bool = True) -> None:
	"""Load the road graph and start the live-data refresher (called at app startup)."""
	global _store
	load_network()
	_store = RedisStore()
	_store.connect()  # optional: without Redis the audit log lives in data/live/audit_log.jsonl
	if start_live:
		get_service().start()


def redis_store() -> RedisStore | None:
	return _store if (_store is not None and _store.client is not None) else None


def network() -> RoadNetwork:
	return load_network()


def live_service() -> LiveAirService:
	return get_service()
