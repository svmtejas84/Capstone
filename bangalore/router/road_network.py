"""Bengaluru road network for the web app: arrays, not NetworkX.

The full OSM drive graph has 154,902 nodes and about 408k directed arcs. Building a
NetworkX graph and looping over it in Python on every request (what the old API
did) takes tens of seconds. Here the graph lives in NumPy arrays and routes come
from SciPy's compiled Dijkstra on a sparse matrix, which answers a city-wide
query in a fraction of a second.

Source: router/assets/bangalore_roads.npz, built by scripts/build_routing_graph.py
from files already in the repository. That graph stores every street both ways, so
one-way rules come from router/assets/bangalore_oneway.npz (OpenStreetMap one-way
tags, built by scripts/fetch_osm_oneway.py): cars, two-wheelers and cyclists may not
go against them. Without it, a local OSM edge table
data/graphs/bangalore_utm_edges.parquet is used if present.
"""
from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field
from functools import cached_property
from itertools import pairwise
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.spatial import cKDTree

from router.terrain_cost import MAX_GRADE, MIN_RUN_M, speed_factor, ventilation_factor

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
ASSET_PATH = ROOT / "router/assets/bangalore_roads.npz"
OSM_EDGES_PATH = ROOT / "data/graphs/bangalore_utm_edges.parquet"
ONEWAY_PATH = ROOT / "router/assets/bangalore_oneway.npz"

MODES = ("jogger", "cyclist", "two_wheeler", "car")

# Flat-ground speeds. Walkers and cyclists keep the speeds of the original router;
# motor vehicles use congested urban speeds by road class (km/h), because a single
# 54 km/h figure badly overstates how fast anyone crosses Bengaluru.
_FLAT_SPEED_MPS = {"jogger": 1.4, "cyclist": 6.0}
_MOTOR_KMH = {
	"motorway": 45.0, "motorway_link": 30.0, "trunk": 32.0, "trunk_link": 25.0,
	"primary": 26.0, "primary_link": 22.0, "secondary": 23.0, "secondary_link": 20.0,
	"tertiary": 20.0, "tertiary_link": 18.0, "unclassified": 17.0, "road": 17.0,
	"residential": 15.0, "living_street": 10.0, "busway": 20.0,
}
_TWO_WHEELER_BONUS = 1.10  # two-wheelers filter through queues

# Roads a mode may not use. Pedestrians and cyclists are kept off access-controlled
# motorways; nobody but buses uses a busway.
_FORBIDDEN = {
	"jogger": {"motorway", "motorway_link", "busway"},
	"cyclist": {"motorway", "motorway_link", "busway"},
	"two_wheeler": {"busway"},
	"car": {"busway"},
}


@dataclass
class ModeWeights:
	allowed: np.ndarray            # bool per arc
	time_s: np.ndarray             # seconds per arc
	ventilation: np.ndarray        # breathing-rate multiplier per arc (1 on the flat)


@dataclass
class RoadNetwork:
	osmid: np.ndarray
	lat: np.ndarray
	lon: np.ndarray
	x: np.ndarray
	y: np.ndarray
	elevation: np.ndarray
	u: np.ndarray
	v: np.ndarray
	length: np.ndarray
	highway: np.ndarray
	categories: list[str]
	oneway_source: str = "none (tensor arcs are symmetrised)"
	_mode_cache: dict[str, ModeWeights] = field(default_factory=dict)
	_routable_cache: dict[int, tuple[np.ndarray, np.ndarray]] = field(default_factory=dict)
	_lock: threading.Lock = field(default_factory=threading.Lock)

	@property
	def n_nodes(self) -> int:
		return int(self.lat.shape[0])

	@property
	def n_edges(self) -> int:
		return int(self.u.shape[0])

	@cached_property
	def highway_name(self) -> np.ndarray:
		return np.array(self.categories, dtype=object)[self.highway]

	@cached_property
	def grade(self) -> np.ndarray:
		rise = self.elevation[self.v].astype(np.float64) - self.elevation[self.u].astype(np.float64)
		run = np.maximum(MIN_RUN_M, self.length.astype(np.float64))
		g = np.clip(rise / run, -MAX_GRADE, MAX_GRADE)
		g[~np.isfinite(g)] = 0.0
		return g

	@cached_property
	def mid_lat(self) -> np.ndarray:
		return (self.lat[self.u] + self.lat[self.v]) / 2.0

	@cached_property
	def mid_lon(self) -> np.ndarray:
		return (self.lon[self.u] + self.lon[self.v]) / 2.0

	@cached_property
	def mid_x(self) -> np.ndarray:
		return (self.x[self.u] + self.x[self.v]) / 2.0

	@cached_property
	def mid_y(self) -> np.ndarray:
		return (self.y[self.u] + self.y[self.v]) / 2.0

	@cached_property
	def _kdtree(self) -> cKDTree:
		return cKDTree(np.column_stack([self.x, self.y]))

	@cached_property
	def _mid_tree(self) -> cKDTree:
		"""Segment midpoints, for matching GPS fixes to roads."""
		return cKDTree(np.column_stack([self.mid_x, self.mid_y]))

	@cached_property
	def _edge_lookup(self) -> dict[tuple[int, int], int]:
		return {(int(a), int(b)): i for i, (a, b) in enumerate(zip(self.u.tolist(), self.v.tolist()))}

	@cached_property
	def motor_allowed_direction(self) -> np.ndarray:
		return np.ones(self.n_edges, dtype=bool)

	@cached_property
	def cycle_allowed_direction(self) -> np.ndarray:
		return np.ones(self.n_edges, dtype=bool)

	def edge_id(self, a: int, b: int) -> int | None:
		return self._edge_lookup.get((int(a), int(b)))

	def bbox(self) -> tuple[float, float, float, float]:
		return (float(self.lat.min()), float(self.lon.min()), float(self.lat.max()), float(self.lon.max()))

	def routable_nodes(self, allowed_edges: np.ndarray) -> np.ndarray:
		"""Nodes in the largest strongly connected part of the usable arcs.

		With one-way streets some corners can be entered but not left (or the reverse);
		snapping a start or end there would make the route impossible.
		"""
		key = id(allowed_edges)
		hit = self._routable_cache.get(key)
		if hit is not None and hit[0] is allowed_edges:
			return hit[1]
		from scipy.sparse.csgraph import connected_components

		a = np.asarray(allowed_edges, dtype=bool)
		matrix = sparse.csr_matrix((np.ones(int(a.sum())), (self.u[a], self.v[a])), shape=(self.n_nodes, self.n_nodes))
		_, labels = connected_components(matrix, directed=True, connection="strong")
		touched = np.zeros(self.n_nodes, dtype=bool)
		touched[self.u[a]] = True
		touched[self.v[a]] = True
		main = np.bincount(labels[touched]).argmax() if touched.any() else 0
		mask = (labels == main) & touched
		self._routable_cache[key] = (allowed_edges, mask)
		return mask

	def nearest_node(self, lat: float, lon: float, allowed_edges: np.ndarray | None = None) -> tuple[int, float]:
		"""Nearest node (index, metres) that touches at least one usable arc."""
		from router.geo import wgs84_to_utm

		x, y = wgs84_to_utm(lon, lat)
		usable = None if allowed_edges is None else self.routable_nodes(allowed_edges)
		dist, idx = self._kdtree.query([x, y], k=16)
		for d, i in zip(np.atleast_1d(dist), np.atleast_1d(idx)):
			if usable is None or usable[int(i)]:
				return int(i), float(d)
		return int(np.atleast_1d(idx)[0]), float(np.atleast_1d(dist)[0])

	def mode_weights(self, mode: str) -> ModeWeights:
		with self._lock:
			cached = self._mode_cache.get(mode)
			if cached is not None:
				return cached
			names = self.highway_name
			forbidden = _FORBIDDEN.get(mode, set())
			allowed = ~np.isin(names, list(forbidden)) if forbidden else np.ones(self.n_edges, dtype=bool)
			grade = self.grade
			if mode == "cyclist":
				allowed &= self.cycle_allowed_direction
			if mode in ("two_wheeler", "car"):
				allowed &= self.motor_allowed_direction
				kmh = np.array([_MOTOR_KMH.get(n, 17.0) for n in self.categories], dtype=np.float64)[self.highway]
				if mode == "two_wheeler":
					kmh = kmh * _TWO_WHEELER_BONUS
				speed = kmh / 3.6
				vent = np.ones(self.n_edges)
			else:
				# The terrain functions are scalar; evaluate them on a grade grid and interpolate.
				grid = np.linspace(-MAX_GRADE, MAX_GRADE, 601)
				sf = np.array([speed_factor(mode, g) for g in grid])
				vf = np.array([ventilation_factor(mode, g) for g in grid])
				speed = _FLAT_SPEED_MPS[mode] * np.interp(grade, grid, sf)
				vent = np.interp(grade, grid, vf)
			time_s = self.length.astype(np.float64) / np.maximum(0.1, speed)
			weights = ModeWeights(allowed=allowed, time_s=time_s, ventilation=vent)
			self._mode_cache[mode] = weights
			return weights

	def shortest_path(self, cost: np.ndarray, allowed: np.ndarray, source: int, target: int) -> list[int] | None:
		"""Node path minimising the sum of `cost` over allowed arcs (SciPy Dijkstra)."""
		mask = allowed & np.isfinite(cost)
		# csgraph treats explicit zeros as missing edges: keep every weight strictly positive.
		w = np.maximum(cost[mask], 1e-9)
		matrix = sparse.csr_matrix((w, (self.u[mask], self.v[mask])), shape=(self.n_nodes, self.n_nodes))
		from scipy.sparse.csgraph import dijkstra

		dist, pred = dijkstra(matrix, directed=True, indices=source, return_predecessors=True)
		if not np.isfinite(dist[target]):
			return None
		path = [int(target)]
		while path[-1] != source:
			prev = int(pred[path[-1]])
			if prev < 0:
				return None
			path.append(prev)
		path.reverse()
		return path

	def path_edges(self, path: list[int]) -> list[int]:
		ids = []
		for a, b in pairwise(path):
			eid = self.edge_id(a, b)
			if eid is None:
				raise ValueError(f"no arc {a}->{b}")
			ids.append(eid)
		return ids


_NETWORK: RoadNetwork | None = None
_NETWORK_LOCK = threading.Lock()


def _apply_oneway_asset(net: RoadNetwork, path: Path = ONEWAY_PATH) -> bool:
	"""Forbid travel against OSM one-way streets (scripts/fetch_osm_oneway.py builds the file).

	An arc a->b is closed to vehicles when OSM has b->a as a one-way arc and no a->b arc.
	Cyclists may still use it where OSM marks a contraflow cycle lane. Walkers are never limited.
	"""
	if not path.exists():
		return False
	try:
		data = np.load(path, allow_pickle=False)
		ou, ov = data["oneway_u"].tolist(), data["oneway_v"].tolist()
		contra = data["bicycle_contraflow"].tolist() if "bicycle_contraflow" in data.files else [False] * len(ou)
		oneway = set(zip(ou, ov))
		contraflow = {pair for pair, c in zip(zip(ou, ov), contra) if c}
		osm_u = net.osmid[net.u].tolist()
		osm_v = net.osmid[net.v].tolist()
		motor = np.ones(net.n_edges, dtype=bool)
		cycle = np.ones(net.n_edges, dtype=bool)
		for i, (a, b) in enumerate(zip(osm_u, osm_v)):
			if (b, a) in oneway and (a, b) not in oneway:
				motor[i] = False
				cycle[i] = (b, a) in contraflow
		net.__dict__["motor_allowed_direction"] = motor
		net.__dict__["cycle_allowed_direction"] = cycle
		fetched = str(data["fetched"]) if "fetched" in data.files else "unknown date"
		net.oneway_source = f"OpenStreetMap one-way tags ({fetched}): {int((~motor).sum())} arcs closed against traffic"
		logger.info("one-way: %d of %d arcs closed to vehicles", int((~motor).sum()), net.n_edges)
		return True
	except Exception as exc:  # noqa: BLE001 - a broken optional asset must not stop the app
		logger.warning("could not read %s: %s", path, exc)
		return False


def _apply_osm_oneway(net: RoadNetwork) -> None:
	if not OSM_EDGES_PATH.exists():
		return
	try:
		import pandas as pd

		table = pd.read_parquet(OSM_EDGES_PATH)
		cols = {c.lower(): c for c in table.columns}
		if "u" not in cols or "v" not in cols:
			return
		pairs = set(zip(table[cols["u"]].astype("int64").tolist(), table[cols["v"]].astype("int64").tolist()))
		osm_u = net.osmid[net.u]
		osm_v = net.osmid[net.v]
		direction = np.fromiter(((int(a), int(b)) in pairs for a, b in zip(osm_u, osm_v)), dtype=bool, count=net.n_edges)
		if direction.mean() < 0.5:
			logger.warning("OSM edge table matched only %.0f%% of arcs; ignoring it", 100 * direction.mean())
			return
		net.__dict__["motor_allowed_direction"] = direction
		net.oneway_source = f"OSM edge table {OSM_EDGES_PATH.name}"
	except Exception as exc:  # noqa: BLE001 - pragma: no cover - optional local file
		logger.warning("could not read %s: %s", OSM_EDGES_PATH, exc)


def load_network(path: Path = ASSET_PATH) -> RoadNetwork:
	global _NETWORK
	with _NETWORK_LOCK:
		if _NETWORK is not None:
			return _NETWORK
		if not path.exists():
			raise FileNotFoundError(
				f"{path} is missing. Build it with `python -m scripts.build_routing_graph` from bangalore/."
			)
		data = np.load(path, allow_pickle=False)
		net = RoadNetwork(
			osmid=data["osmid"], lat=data["lat"], lon=data["lon"], x=data["utm_x"], y=data["utm_y"],
			elevation=data["elevation"], u=data["u"].astype(np.int64), v=data["v"].astype(np.int64),
			length=data["length"], highway=data["highway"], categories=[str(c) for c in data["highway_categories"]],
		)
		if not _apply_oneway_asset(net):
			_apply_osm_oneway(net)
		_ = net._kdtree
		logger.info("road network: %d nodes, %d arcs", net.n_nodes, net.n_edges)
		_NETWORK = net
		return net
