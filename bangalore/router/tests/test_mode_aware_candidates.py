import numpy as np

from matcher.commuter_model import Commuter
from router.exposure import ExposureField
from router.road_network import RoadNetwork
from router.routing_engine import build_cohort, plan


def _toy_network() -> RoadNetwork:
	# Path 0→1→3 is longer but clean; path 0→2→3 is shorter but dirty.
	lat = np.array([12.90, 12.91, 12.90, 12.92])
	lon = np.array([77.60, 77.61, 77.605, 77.62])
	from router.geo import wgs84_to_utm

	x, y = wgs84_to_utm(lon, lat)
	u = np.array([0, 1, 0, 2, 1, 3, 2, 3])
	v = np.array([1, 3, 2, 3, 0, 1, 0, 2])
	length = np.array([1000, 1000, 600, 600, 1000, 1000, 600, 600], dtype=np.float32)
	return RoadNetwork(osmid=np.arange(4), lat=lat, lon=lon, x=np.asarray(x), y=np.asarray(y),
					   elevation=np.zeros(4, dtype=np.float32), u=u, v=v, length=length,
					   highway=np.zeros(8, dtype=np.uint8), categories=["residential"])


def _field(net: RoadNetwork) -> ExposureField:
	conc = np.array([10, 10, 60, 60, 10, 10, 60, 60], dtype=float)
	return ExposureField(key="t", concentration=conc, background=conc, wind_speed=0, wind_direction=0, n_ground=1, n_model=0)


def test_cleanest_and_fastest_candidates_differ() -> None:
	net = _toy_network()
	result = plan(net, _field(net), (12.90, 77.60), (12.92, 77.62), "jogger")
	labels = {c["label"]: c for c in result["candidates"]}
	assert labels["Cleanest air"]["node_ids"] == [0, 1, 3]
	assert labels["Fastest"]["node_ids"] == [0, 2, 3]
	assert labels["Cleanest air"]["dose_ug"] < labels["Fastest"]["dose_ug"]
	assert sum(c["recommended"] for c in result["candidates"]) == 1


def test_explicit_commuter_counts_build_the_requested_cohort() -> None:
	requester = Commuter(id="requester", mode="cyclist")
	cohort = build_cohort(requester, {"jogger": 2, "cyclist": 3, "two_wheeler": 1, "car": 4})
	assert len(cohort) == 10
	assert sum(c.mode == "cyclist" for c in cohort) == 3
	assert build_cohort(requester, None) == [requester]


def test_cohort_allocation_respects_capacity() -> None:
	net = _toy_network()
	result = plan(net, _field(net), (12.90, 77.60), (12.92, 77.62), "jogger",
				  commuter_counts={"jogger": 30, "cyclist": 30, "two_wheeler": 30, "car": 30})
	assert result["matching_applied"] is True
	for cand in result["candidates"]:
		assert sum(cand["assigned"].values()) <= cand["capacity"]
