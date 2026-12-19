"""Download Bengaluru's one-way streets from OpenStreetMap for the router.

The routing graph (router/assets/bangalore_roads.npz) comes from the GNN tensor, which
stores every street in both directions. This script fetches the current OSM drive
network with osmnx (same simplification as the original graph) and saves the
one-way arcs as OSM node-id pairs. router/road_network.py then forbids driving or
cycling an arc against its one-way direction.

Run from bangalore/ (needs internet; CI runs it in .github/workflows/osm-oneway.yml):
    python -m scripts.fetch_osm_oneway
Output: router/assets/bangalore_oneway.npz  (oneway_u, oneway_v, bicycle_contraflow, fetched)
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import osmnx as ox

ROOT = Path(__file__).resolve().parents[1]
GRAPH = ROOT / "router/assets/bangalore_roads.npz"
OUT = ROOT / "router/assets/bangalore_oneway.npz"


def _flag(value: object) -> bool:
	if isinstance(value, list):
		return any(_flag(v) for v in value)
	return str(value).lower() in {"no", "false", "0"}


def main() -> None:
	g = np.load(GRAPH, allow_pickle=False)
	north, south = float(g["lat"].max()) + 0.002, float(g["lat"].min()) - 0.002
	east, west = float(g["lon"].max()) + 0.002, float(g["lon"].min()) - 0.002
	ox.settings.useful_tags_way = [*ox.settings.useful_tags_way, "oneway:bicycle", "cycleway"]
	ox.settings.requests_timeout = 600
	graph = ox.graph_from_bbox((west, south, east, north), network_type="drive", simplify=True, retain_all=True)
	us, vs, contra = [], [], []
	for u, v, data in graph.edges(data=True):
		if not data.get("oneway", False):
			continue
		us.append(int(u))
		vs.append(int(v))
		contra.append(_flag(data.get("oneway:bicycle")) or str(data.get("cycleway", "")).startswith("opposite"))
	known = set(map(int, g["osmid"].tolist()))
	matched = sum(1 for a, b in zip(us, vs) if a in known and b in known)
	print(f"{graph.number_of_edges()} OSM drive arcs, {len(us)} one-way, {matched} with both ends in the router graph")
	np.savez_compressed(
		OUT,
		oneway_u=np.array(us, dtype=np.int64),
		oneway_v=np.array(vs, dtype=np.int64),
		bicycle_contraflow=np.array(contra, dtype=bool),
		fetched=np.array(dt.datetime.now(dt.UTC).strftime("%Y-%m-%d")),
	)
	print(f"wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
	main()
