# Fudge Routing · Bengaluru web + Android app

Toxicity-aware directions for Bengaluru: a FastAPI backend (`bangalore/router/`) and a React + MapLibre frontend (`app/frontend/`).
The UI design comes from the `frontend` branch of `tharun242005/urban-toxicity-navigation`; everything behind it is wired to this repository's Bengaluru backend.

## Run it (one command)

From the repository root:

```bash
./start.sh            # macOS / Linux
start.cmd             # Windows
```

Needs Python 3.11+ and Node.js 18+. The first run creates `bangalore/.venv-app`, installs `app/requirements.txt` and runs `npm install` (a minute or two); later runs start in seconds. It starts the API on 127.0.0.1:8000 and the app on 127.0.0.1:5173 (or the next free ports), opens the browser, and stops both on Ctrl+C.
Options: `--no-browser`, `--api-port N`, `--web-port N`, `--offline` (never call the live APIs).

## Live data and keys

Put keys in `bangalore/.env` (template: `bangalore/.env.example`):

| Source | Key | What it gives |
|---|---|---|
| OpenAQ v3 | `OPENAQ_API_KEY` | PM2.5 / NO2 / PM10 from the 23 CPCB/KSPCB monitors in `data/raw/stations/meta.parquet` |
| WAQI (aqicn.org) | `AQICN_TOKEN` | Every WAQI station in the city box; PM2.5 AQI converted back to µg/m³ |
| Open-Meteo air quality | none | CAMS model PM2.5 on a 3×3 grid over the city |
| Open-Meteo forecast | none | Current wind, temperature, humidity |

Refresh is every `INGESTION_REFRESH_MINUTES` (default 15). Every source's status, point count and observation time is shown in the app (top-bar chip, Live air page, each route result). Modes: **live** (ground monitors answered), **model-only** (only CAMS), **cached** (last good snapshot in `data/live/latest_snapshot.json`), **offline** (bundled research snapshot `router/assets/offline_snapshot.json`). Redis is optional; nothing requires it.

## API

| Endpoint | Purpose |
|---|---|
| `GET /health`, `GET /meta` | status, road graph size, exposure-model description |
| `GET /data/status`, `POST /data/refresh`, `GET /data/history` | provenance: fetched time, sources, next refresh |
| `GET /plume` | monitor/model points, sampled street PM2.5, downwind zone |
| `GET /network/air[?bbox=lat0,lon0,lat1,lon1]` | road segments with PM2.5 (major roads, or every street in view) |
| `POST /route` | candidates (cleanest / fastest / balanced / alternatives), recommendation, optional cohort allocation, audit hash |
| `GET /audit/{hash}`, `GET /audit` | re-hash and verify a stored route; recent records |
| `GET /geocode?q=` | place search inside Bengaluru (local gazetteer, then bounded Nominatim) |

The Vite dev server proxies `/api/*` to the backend, which serves every route under both `/` and `/api`.

## What changed from the old API

- **Road graph:** `router/assets/bangalore_roads.npz` (6.8 MB, built by `python -m scripts.build_routing_graph` from `topology_graph.pt` + `nodes_elevation_true.parquet`). No OSM download and no PyTorch at runtime. One-way rules are restored only if `data/graphs/bangalore_utm_edges.parquet` exists locally.
- **Routing:** SciPy Dijkstra on sparse arrays (~0.1 s per search) instead of NetworkX over 400k edges per request, which took tens of seconds.
- **Exposure:** IDW of all live points onto every segment plus a wind-diluted near-road increment (`router/exposure.py`). The old field interpolated one or two points, so every street had nearly the same value.
- **Allocation:** unchanged allocator (`matcher/edge_capacity_da.py`), now fed per-route and per-segment capacities from road class; cohorts capped at 400 to stay interactive. Per-route assignment counts are returned.
- **Audit:** records persist to `data/live/audit_log.jsonl` (and Redis if present); verification re-computes the SHA-256, so an edited record shows as tampered.
- **Downwind zone:** computed from live wind and the most polluted monitor (was a fixed polygon).
- **Removed:** Google Routes baseline (needed a Google key and a non-Bengaluru backend), dark theme.

## Design

Warm beige paper surface, Google-Maps-style floating cards, white roads and pill controls. Basemap: OpenFreeMap Positron recoloured to the paper palette (`src/lib/mapStyle.ts`); without internet the app draws Bengaluru's roads itself from the backend graph. PM2.5 colours follow the CPCB National AQI bands. Fonts (bundled, no CDN): Source Serif 4 for headings (closest open serif to Claude's), Hanken Grotesk for interface text, IBM Plex Mono for hashes.

## Tests

```bash
cd bangalore && python -m pytest router/tests matcher/tests
cd bangalore/app/frontend && npx tsc --noEmit -p . && npx vite build
```
