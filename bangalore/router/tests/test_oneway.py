import numpy as np

from router.road_network import RoadNetwork, _apply_oneway_asset


def _net() -> RoadNetwork:
	# Three nodes in a line: 10 <-> 20 <-> 30, every street stored both ways.
	osmid = np.array([10, 20, 30])
	u = np.array([0, 1, 1, 2])
	v = np.array([1, 0, 2, 1])
	lat = np.array([12.97, 12.971, 12.972])
	lon = np.array([77.59, 77.59, 77.59])
	return RoadNetwork(osmid=osmid, lat=lat, lon=lon, x=np.zeros(3), y=np.zeros(3), elevation=np.zeros(3),
		u=u, v=v, length=np.full(4, 100.0), highway=np.zeros(4, dtype=int), categories=["residential"])


def test_oneway_closes_reverse_direction(tmp_path):
	path = tmp_path / "oneway.npz"
	# 10 -> 20 is one-way (no contraflow); 20 -> 30 is one-way with a contraflow cycle lane.
	np.savez(path, oneway_u=np.array([10, 20]), oneway_v=np.array([20, 30]),
		bicycle_contraflow=np.array([False, True]), fetched=np.array("2026-12-19"))
	net = _net()
	assert _apply_oneway_asset(net, path)
	assert net.motor_allowed_direction.tolist() == [True, False, True, False]
	assert net.cycle_allowed_direction.tolist() == [True, False, True, True]
	assert "2 arcs closed" in net.oneway_source


def test_missing_asset_keeps_two_way(tmp_path):
	net = _net()
	assert not _apply_oneway_asset(net, tmp_path / "missing.npz")
	assert net.motor_allowed_direction.all()
