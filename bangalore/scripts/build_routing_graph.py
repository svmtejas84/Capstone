"""Build the compact Bengaluru routing graph used by the web app.

The web app must start without network access and without PyTorch, so it reads a
small NumPy archive instead of the 45 MB PyG tensor or an OSM download. This script
derives that archive from files already in the repository:

  data/processed/graph/topology_graph.pt          154,902 nodes, 424,550 directed arcs
                                                  (length + one-hot OSM highway class)
  data/processed/graph/nodes_elevation_true.parquet  OSM node id, UTM 43N x/y, SRTM elevation

Node order in the two files is the same (both come from scripts/build_graph_tensors.py).
Parallel arcs between the same ordered pair are collapsed to the shortest one.
The tensor symmetrises edges for message passing, so one-way restrictions are not
preserved; router/road_network.py restores them when the OSM edge table
data/graphs/bangalore_utm_edges.parquet is present locally.

Run from bangalore/:  python -m scripts.build_routing_graph
Output:               router/assets/bangalore_roads.npz
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import torch
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
TOPOLOGY = ROOT / "data/processed/graph/topology_graph.pt"
NODES = ROOT / "data/processed/graph/nodes_elevation_true.parquet"
OUT = ROOT / "router/assets/bangalore_roads.npz"
OFFLINE = ROOT / "router/assets/offline_snapshot.json"
STATIONS = ROOT / "data/raw/stations/meta.parquet"


def main() -> None:
	graph = torch.load(TOPOLOGY, map_location="cpu", weights_only=False)
	nodes = pd.read_parquet(NODES)
	if len(nodes) != int(graph["num_nodes"]):
		raise SystemExit("node table and topology tensor disagree on node count")

	to_wgs = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)
	lon, lat = to_wgs.transform(nodes.utm_x.to_numpy(), nodes.utm_y.to_numpy())

	edge_index = graph["edge_index"].numpy().astype(np.int64)
	edge_attr = graph["edge_attr"].numpy()
	length = edge_attr[:, 0].astype(np.float32)
	highway = edge_attr[:, 1:].argmax(axis=1).astype(np.uint8)
	categories = list(graph["highway_categories"])

	frame = pd.DataFrame({"u": edge_index[0], "v": edge_index[1], "length": length, "highway": highway})
	frame = frame[frame.u != frame.v]
	frame = frame.sort_values("length").drop_duplicates(["u", "v"], keep="first").sort_values(["u", "v"])

	OUT.parent.mkdir(parents=True, exist_ok=True)
	np.savez_compressed(
		OUT,
		osmid=nodes.osmid.to_numpy(np.int64),
		lat=np.asarray(lat, dtype=np.float64),
		lon=np.asarray(lon, dtype=np.float64),
		utm_x=nodes.utm_x.to_numpy(np.float64),
		utm_y=nodes.utm_y.to_numpy(np.float64),
		elevation=nodes.elevation_true.to_numpy(np.float32),
		u=frame.u.to_numpy(np.int32),
		v=frame.v.to_numpy(np.int32),
		length=frame.length.to_numpy(np.float32),
		highway=frame.highway.to_numpy(np.uint8),
		highway_categories=np.array(categories),
	)
	write_offline_snapshot(graph, nodes)
	print(f"wrote {OUT} ({OUT.stat().st_size / 1e6:.1f} MB): {len(nodes)} nodes, {len(frame)} arcs")


def write_offline_snapshot(graph: dict, nodes: pd.DataFrame) -> None:
	"""Fallback for a first start with no network: the station-node values stored in the research tensor."""
	import json

	from scipy.spatial import cKDTree

	to_utm = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)
	schema = list(graph["node_feature_schema"])
	x = graph["x"].numpy()
	tree = cKDTree(np.column_stack([nodes.utm_x.to_numpy(), nodes.utm_y.to_numpy()]))
	points = []
	for rec in pd.read_parquet(STATIONS).to_dict("records"):
		sx, sy = to_utm.transform(rec["lon"], rec["lat"])
		_, idx = tree.query([sx, sy])
		row = x[int(idx)]
		points.append({
			"id": f"research:{int(rec['id'])}", "name": str(rec["name"]), "lat": float(rec["lat"]), "lon": float(rec["lon"]),
			"pm25": round(float(row[schema.index("station_pm25")]), 1), "no2": round(float(row[schema.index("station_no2")]), 1),
			"pm10": round(float(row[schema.index("station_pm10")]), 1), "source": "research-snapshot", "kind": "ground",
			"observed_at": None,
		})
	g = x[0]
	weather = {k: float(g[schema.index("weather_" + k)]) for k in (
		"wind_speed_10m", "wind_direction_10m", "wind_gusts_10m", "temperature_2m", "relative_humidity_2m", "surface_pressure")}
	weather.update(source="research-snapshot", observed_at=None)
	snapshot = {
		"fetched_at": None,
		"mode": "offline",
		"notice": "Offline: no live source has answered yet. Values are the station-node features stored in "
				  "data/processed/graph/topology_graph.pt, not current air.",
		"points": points,
		"weather": weather,
		"city_pm25": round(float(np.mean([p["pm25"] for p in points])), 1),
		"sources": [{"id": "research-snapshot", "name": "Research graph tensor (topology_graph.pt)",
					 "url": "data/processed/graph/topology_graph.pt", "kind": "ground", "status": "ok",
					 "detail": f"{len(points)} OpenAQ station locations", "points": len(points),
					 "fetched_at": None, "latest_observation": None}],
	}
	OFFLINE.write_text(json.dumps(snapshot, indent=1))


if __name__ == "__main__":
	main()
