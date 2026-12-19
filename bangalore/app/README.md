# Fudge Routing · Bengaluru web + Android app

Run `./start.sh` for the web app, `./start.sh --lan` when the Android app should connect.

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

## Android app (Samsung Galaxy)

**Install:** open the latest release, [android-latest](https://github.com/svmtejas84/Capstone/releases/tag/android-latest), on the phone, download `FudgeRouting.apk` and open it (allow "Install unknown apps" for the browser once). Every push to `main` that touches the frontend rebuilds it (`.github/workflows/android.yml`).

**Connect it to the backend:** on the laptop run `./start.sh --lan`. It prints an address such as `192.168.1.20:8000`; enter it in the app under *Settings > Server*, with the phone on the same Wi-Fi. If the phone cannot connect, allow Python through the laptop firewall for private networks.

**What the app adds:**
- *Navigate* tab: Google-Maps-style turn-by-turn guidance on the cleanest, balanced or fastest route. It follows the GPS, plans again from where you are when you leave the route, and every two minutes (or whenever the air data refreshes) switches to a route that would cut the rest of the trip's PM2.5 dose by 10% or more. "Simulate" runs a trip along the route for demos.
- *Samsung Health*: through Health Connect, which is how Samsung Health exchanges data with other apps (Samsung's own SDK is partner-only). Finished trips are saved as workouts with their GPS route and distance; heart rate from a Galaxy Watch is read during a trip. In Samsung Health turn on *Settings > Health Connect*. Native code: `frontend/android/app/src/main/java/app/fudgerouting/health/FudgeHealthPlugin.kt`.
- *Strava*: connect once, upload walks and rides, and see the PM2.5 you breathed on recent activities. Create an API app at strava.com/settings/api with *Authorization Callback Domain* `fudgerouting`, and add `STRAVA_CLIENT_ID` / `STRAVA_CLIENT_SECRET` to `bangalore/.env`. The secret never leaves the backend.

**Build it yourself:** `cd bangalore/app/frontend && npm run build && npx cap sync android && cd android && ./gradlew assembleDebug` (needs Node 24, JDK 21 and the Android SDK, or open `android/` in Android Studio).

## Place search: Google Maps

Searching for places, naming your GPS position and naming a dropped pin use Google Maps when `GOOGLE_MAPS_API_KEY` is in `bangalore/.env`. The backend calls Places API (New) Autocomplete, Place Details and the Geocoding API, limited to the Bengaluru road-network box, so the key never ships in the web page or the APK. In Google Cloud, enable **Places API (New)** and **Geocoding API** for the key. Each search plus the chosen place is billed as one autocomplete session. Routing, exposure and forecasting still run on the OpenStreetMap (osmnx) road graph. Without a key, search falls back to the built-in locality list plus OpenStreetMap Nominatim.

## Google sign-in

Settings > Account has **Sign in with Google** (web and Android). The backend verifies the Google ID token and keeps a small account file per user in `data/live/accounts/`, so trips you finish are saved to your account and follow you between the browser and the phone. Sign-in is optional; everything else works without it.

1. In Google Cloud (same project as the Maps key), set up the **OAuth consent screen** (External, testing mode) and add your Google account as a test user.
2. Create an OAuth client of type **Web application**. Authorised JavaScript origins: `http://localhost:5173` (add more ports if the launcher picks another). Put its client ID in `bangalore/.env` as `GOOGLE_OAUTH_CLIENT_ID`. The APK uses this same ID.
3. For the APK, also create an OAuth client of type **Android**: package `app.fudgerouting`, SHA-1 of the signing key. Run `bash app/frontend/android/make-signing-key.sh` once: it makes a permanent release key, prints its SHA-1, and stores the four `FUDGE_KEYSTORE_*` / `FUDGE_KEY_*` GitHub secrets so CI signs every APK with it (and updates install over the old one).

Open the web app at `http://localhost:…` (the launcher does this); Google refuses sign-in from `127.0.0.1`.

## One-way streets

Cars, two-wheelers and cyclists are routed only with the traffic on one-way streets (OpenStreetMap tags, about 18,600 one-way stretches in Bengaluru, stored in `router/assets/bangalore_oneway.npz`). Walkers may use either direction. Contraflow cycle lanes marked in OSM are allowed for cyclists. To pick up newer OSM edits, run the **OSM one-way streets** workflow from the GitHub Actions tab; it re-downloads the tags and commits the file. Turn bans (no right turn, no U-turn) and lane guidance are not modelled yet.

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
