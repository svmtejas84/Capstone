#!/usr/bin/env python3
"""How much does real terrain change routing doses in Bengaluru?

Uses the routing graph with SRTM node elevations (gnn.graph_builder.attach_elevation)
and router/terrain_cost.py. Concentration is held at 1 µg/m³ everywhere, so every
difference comes from terrain alone (time on the edge x breathing rate).

For 300 random origin-destination pairs 2-8 km apart (seed 2026) and each active mode:
  * the flat-model dose of the flat-optimal route vs its true (slope-aware) dose
  * whether the slope-aware least-dose route differs from the flat one, and by how much it
    lowers the true dose
Writes results/terrain_routing_effect.{json,md}.
Run from bangalore/:  python scripts/terrain_routing_effect.py
"""
from __future__ import annotations

import json
from pathlib import Path

import networkx as nx
import numpy as np

from gnn.graph_builder import load_utm_graph
from router.api.routes import _edge_dose_from, _speed_mps_for_mode

OUT = Path("results/terrain_routing_effect")
MODES = ("walking", "cyclist")
PAIRS, SEED = 300, 2026


def main():
    g = load_utm_graph()
    d = nx.DiGraph()
    for u, v, a in g.edges(data=True):
        if not d.has_edge(u, v) or a.get("length", 1) < d[u][v]["length"]:
            d.add_edge(u, v, length=float(a.get("length", 1.0)), grade=float(a.get("grade", 0.0)))
    lengths = np.array([a["length"] for *_, a in d.edges(data=True)])
    grades = np.array([a["grade"] for *_, a in d.edges(data=True)])
    w = lengths/lengths.sum()
    summary = dict(edges=int(d.number_of_edges()), nodes_with_elevation=int(sum("elevation" in a for _, a in g.nodes(data=True))),
                   length_share_abs_grade_over={f"{t:.0%}": float(w[np.abs(grades) > t].sum()) for t in (0.02, 0.04, 0.06, 0.10)},
                   grade_p95=float(np.percentile(np.abs(grades), 95)), grade_max=float(np.abs(grades).max()))
    for mode in MODES:
        flat_speed = _speed_mps_for_mode(mode)
        for u, v, a in d.edges(data=True):
            a[f"true_{mode}"] = _edge_dose_from(a, mode, 1.0)
            a[f"flat_{mode}"] = _edge_dose_from({"length": a["length"]}, mode, 1.0)
        del flat_speed
    nodes = list(max(nx.strongly_connected_components(d), key=len))
    xy = np.array([(g.nodes[n]["x"], g.nodes[n]["y"]) for n in nodes])
    rng = np.random.default_rng(SEED); rows = []
    while len(rows) < PAIRS:
        i, j = rng.integers(len(nodes), size=2)
        dist = float(np.hypot(*(xy[i] - xy[j])))
        if not 2000 <= dist <= 8000:
            continue
        s, t = nodes[i], nodes[j]; row = dict(crow_m=dist)
        for mode in MODES:
            p_flat = nx.shortest_path(d, s, t, weight=f"flat_{mode}")
            p_true = nx.shortest_path(d, s, t, weight=f"true_{mode}")
            cost = lambda p, k: sum(d[a][b][k] for a, b in zip(p[:-1], p[1:]))
            row[mode] = dict(flat_estimate=cost(p_flat, f"flat_{mode}"), flat_route_true=cost(p_flat, f"true_{mode}"),
                             terrain_route_true=cost(p_true, f"true_{mode}"), changed=p_flat != p_true,
                             climb_m=sum(max(0, d[a][b]["grade"])*d[a][b]["length"] for a, b in zip(p_flat[:-1], p_flat[1:])))
        rows.append(row)
    for mode in MODES:
        r = [x[mode] for x in rows]
        under = np.array([x["flat_route_true"]/x["flat_estimate"] - 1 for x in r])
        gain = np.array([1 - x["terrain_route_true"]/x["flat_route_true"] for x in r])
        summary[mode] = dict(pairs=len(r), flat_model_underestimates_dose_pct=dict(mean=100*float(under.mean()),
                             p90=100*float(np.percentile(under, 90)), max=100*float(under.max())),
                             route_changes_pct=100*float(np.mean([x["changed"] for x in r])),
                             dose_saved_by_terrain_aware_route_pct=dict(mean=100*float(gain.mean()),
                             p90=100*float(np.percentile(gain, 90)), max=100*float(gain.max())),
                             mean_climb_m=float(np.mean([x["climb_m"] for x in r])))
    OUT.parent.mkdir(exist_ok=True)
    OUT.with_suffix(".json").write_text(json.dumps(summary, indent=1) + "\n")
    lines = ["# Terrain effect on routing doses (Bengaluru, SRTM)", "",
             f"Road graph: {summary['edges']:,} directed edges; {summary['nodes_with_elevation']:,} nodes with SRTM elevation. "
             f"Share of road length steeper than 2/4/6/10%: " + ", ".join(f"{k} {100*v:.1f}%" for k, v in summary['length_share_abs_grade_over'].items()) + ".",
             "", f"{PAIRS} random origin-destination pairs 2-8 km apart, uniform 1 µg/m³ concentration (terrain effect only).", "",
             "| Mode | Flat model under-estimates true dose (mean / p90 / max) | Least-dose route changes | Dose saved by terrain-aware route (mean / p90 / max) | Mean climb on route |",
             "|---|---|---|---|---|"]
    for mode in MODES:
        m = summary[mode]; u = m["flat_model_underestimates_dose_pct"]; s = m["dose_saved_by_terrain_aware_route_pct"]
        lines.append(f"| {mode} | {u['mean']:.1f}% / {u['p90']:.1f}% / {u['max']:.1f}% | {m['route_changes_pct']:.0f}% of trips | "
                     f"{s['mean']:.2f}% / {s['p90']:.2f}% / {s['max']:.2f}% | {m['mean_climb_m']:.0f} m |")
    OUT.with_suffix(".md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
