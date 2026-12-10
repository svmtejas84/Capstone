# Frontend Architecture

Technical architecture of the **Urban Toxicity Navigation (Bengaluru v1)** React application and its integration with the FastAPI, Redis, ingestion, and ML layers.

## 1. Component Architecture

The application is structured around a thin page layer, a centralized in-memory journey runtime, and domain-grouped presentational/map components:

```text
App (ThemeProvider -> JourneyProvider -> BrowserRouter)
└── AppShell (TopNav + <Outlet /> + conditional Footer)
    ├── HomePage (/)
    ├── NavigatePage (/navigate)
    │   ├── MapErrorBoundary -> NavigationMap (RouteLayer, MapControls, MapLegend)
    │   ├── RoutePlanner (LocationInput, ModeSelector)
    │   └── RouteResultPanel (RouteMetrics, RouteCandidateCard[])
    ├── EnvironmentPage (/environment)
    │   ├── MapErrorBoundary -> LiveAirMap (PollutionLayer, WakeLayer, RouteLayer, MapControls)
    │   └── AirPulse + AgentSim + WakeAlert + PollutionLegend
    ├── InsightsPage (/insights)
    │   ├── ExposureSummary
    │   ├── RouteTradeoffChart (Recharts ScatterChart)
    │   ├── CandidateComparisonChart (Recharts BarChart)
    │   ├── NavigationMap (with optional BaselineRoute overlay)
    │   └── RouteComparison (RouteScoreBreakdown, NeuralExplanation, baseline table, audit link)
    ├── EquilibriumPage (/equilibrium)
    │   ├── NavigationMap
    │   └── EquilibriumPanel (CommuterControls, CorridorCapacityChart)
    ├── AuditPage (/audit)
    │   ├── AuditPanel
    │   └── AuditVerification
    ├── HowItWorksPage (/how-it-works)
    └── NotFoundPage (*)
```

## 2. Page Routing & Shared Layout

Routing is configured in `frontend/src/App.tsx` using `react-router-dom` (`BrowserRouter`, `Routes`, `Route`) nested under `AppShell` (`frontend/src/components/layout/AppShell.tsx`):

- **Immersive map routes** (`/navigate`, `/environment`, `/equilibrium`): `AppShell` omits `Footer` and constrains `<main>` with `minHeight: 0` and `overflow: hidden` so the MapLibre canvas fills the viewport beneath `TopNav` (`--nav-height: 57px`).
- **Scrollable editorial/analytical routes** (`/`, `/insights`, `/audit`, `/how-it-works`, `*`): `AppShell` renders `Footer` below `<main>`.
- **`TopNav`**: runs `useBackendHealth()` once on mount (`GET /health`) to render an online/offline status dot, exposes `ThemeToggle`, and switches to a slide-over drawer below `900px`.

## 3. State Management & Route Persistence

### Centralized In-Memory Runtime (`JourneyRuntime`)
State transitions are owned by the singleton `journeyRuntime` (`frontend/src/runtime/JourneyRuntime.ts`), subscribed to by `JourneyContext` via React 18's `useSyncExternalStore`. Components consume it through `useJourneyContext()`, `useRouteResult()`, and `usePlumeStream()`.

`ActiveJourneyState` contains three slices:
1. `routing`: `origin`, `destination`, `mode` (`'jogger' | 'cyclist' | 'two_wheeler' | 'car'`), `data` (`RouteResponse | null`), `selectedCandidateId`, `loading`, `error`.
2. `liveAir`: `data` (`PlumeResponse | null`), `lastUpdated`, `status` (`'idle' | 'polling' | 'error'`), `error`, and `agent` (`JourneyAgentState | null`).
3. `equilibrium`: `status` (`'idle' | 'simulating' | 'complete' | 'error'`), `result` (`RouteResponse | null`), `error`.

When `planRoute()` succeeds:
- `selectedCandidateId` is set to `response.stable_corridor_id` (falling back to the recommended candidate or first candidate).
- `equilibrium` is reset to `'idle'`.
- `startAgent()` initializes simulated traversal along the chosen corridor (`SIMULATION_SPEED_MULTIPLIER = 60`, ticking every `1_000` ms using mode speeds `1.4` m/s for `jogger`, `6` m/s for `cyclist`, `15` m/s for `two_wheeler`/`car`).
- `ensureLiveAir()` triggers an immediate `GET /plume` and starts a `15_000` ms polling interval.

### Persistence Behavior (Important Implementation Detail)
- **Active routes are stored in memory only:** Navigating between `/navigate`, `/insights`, `/environment`, `/equilibrium`, and `/audit` preserves `JourneyRuntime` state because the SPA does not reload. Refreshing the browser clears `JourneyRuntime`.
- **Legacy helper note:** `frontend/src/lib/routeMetrics.ts` exports `STORAGE_KEY = 'utn_latest_route'` and `isValidRouteResponse()`, with a comment referencing `sessionStorage`. Neither `JourneyRuntime` nor active pages currently read or write `sessionStorage` for routes (`EquilibriumPanel.tsx` imports `STORAGE_KEY` without using it).
- **Theme persistence:** `ThemeProvider` persists the `'dark' | 'light'` selection in `localStorage` under `'utn-theme'` (defaulting to `'light'`).

## 4. Map Rendering & Coordinate Conversion

### MapLibre Lifecycle & Theme Switching
Both `NavigationMap` and `LiveAirMap` follow the same MapLibre lifecycle:
1. Initialize `maplibregl.Map` once on mount centered at `toMapCoord([12.9716, 77.5946])` (`[77.5946, 12.9716]`), zoom `12`.
2. Listen for custom `window` `'map-fly-to'` events (dispatched by `NavigatePage` when a location is selected in `LocationInput`).
3. On `mapStyle` change (via `ThemeToggle`), capture `center`, `zoom`, `bearing`, and `pitch`, set `mapReady = false`, call `map.setStyle(mapStyle)`, and restore the camera + set `mapReady = true` on `style.load` so child layer components (`RouteLayer`, `PollutionLayer`, `WakeLayer`) idempotently re-register their GeoJSON sources and layers.

### Coordinate Ordering
| Context | Order | Notes |
| --- | --- | --- |
| Backend UTM road graph | `[x, y]` (meters) | EPSG:32643 (UTM Zone 43N), projected to WGS84 in `router/api/routes.py` |
| Backend API (`RouteRequest`, `RouteResponse`, `PlumeEdge`) | `[lat, lon]` | WGS84 latitude first |
| Backend API (`plume.wake`) | `[lon, lat]` | GeoJSON `Feature` (`Polygon`) from `gnn/wake_predictor.py` |
| Frontend `RouteLocation` / `JourneyRuntime` | `[lat, lon]` | Internal state matches backend route format |
| MapLibre GL & GeoJSON | `[lon, lat]` | Enforced via `toMapCoord`, `routeToGeoJSON`, and `boundsFromRoute` in `src/lib/geo.ts` |

`src/lib/plume.ts` (`wakeToLatLonRing`) converts `plume.wake` outer ring coordinates from GeoJSON `[lon, lat]` to `[lat, lon]` (and also accepts legacy `[lat, lon][]` arrays) so `JourneyRuntime.tickAgent()` can run `isPointInPolygon(agent.position, ring)` in consistent `[lat, lon]` space, while `WakeLayer.tsx` converts back via `routeToGeoJSON(ring)` for MapLibre.

### H3 Status
H3 spatial indexing is **not present** in the frontend. All map overlays use MapLibre GeoJSON `Point`, `LineString`, and `Polygon` layers directly.

## 5. API Client & Request Lifecycle

`frontend/src/api/client.ts` resolves `API_BASE` from `import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'` (stripping any trailing slash) and wraps `fetch` in `apiFetch<T>()`:
- Sends `Content-Type: application/json`.
- Throws `ApiError(message, 0)` on network/CORS failure.
- Throws `ApiError("API error <status>: <statusText>", status, body)` on non-2xx responses after attempting JSON/text parsing.

### State Handling Matrix (Loading / Success / Empty / Error)
- **Route Planning (`/navigate`):** `JourneyRuntime` guards against concurrent `planRoute` calls (`if (this.state.routing.loading) return null`). Loading displays a spinner banner on `NavigationMap` and `"Planning..."` on the submit button; error renders a banner inside `RoutePlanner`; success updates `RouteResultPanel` and fits map bounds.
- **Insights (`/insights`):** If no route has been planned (`!response || !response.candidates.length`), renders an empty-state screen linking back to `/navigate`.
- **Live Air (`/environment`):** `usePlumeStream` exposes `loading: liveAir.status === 'polling' && !liveAir.data`. Empty plume shows `"No toxicity observations available"` in `AirPulse`; errors render an alert banner when no cached plume exists.
- **Equilibrium (`/equilibrium`):** Without a planned route, prompts the user to plan one on `/navigate`. During simulation (`equilibrium.status === 'simulating'`), disables `"Run Allocation"` and guards duplicate in-flight requests.
- **Audit (`/audit`):** `AuditPage` validates hashes via `getAudit(hash)`, showing loading text on the submit button, `"Audit record not found"` on HTTP 404 or `"Audit service unavailable"` on other errors, and `VERIFIED` / `NOT VERIFIED` in `AuditVerification`.

## 6. Verified Backend API Contracts & Data Flow

All endpoints below are defined in `router/api/routes.py` and typed in `shared/schemas.py` (matched by `frontend/src/api/client.ts`):

### `GET /health`
- **Response:** `{"status": "ok"}`
- **Frontend usage:** `useBackendHealth` (called once on `TopNav` mount).

### `POST /route`
- **Request (`RouteRequest`):**
  - `origin`: `[lat, lon]`
  - `destination`: `[lat, lon]`
  - `mode`: `"jogger" | "cyclist" | "two_wheeler" | "car"`
  - `departure_time` *(optional)*: ISO datetime string (not sent by `RoutePlanner`)
  - `route_model` *(optional)*: `"stpignn" | "persistence" | "stream" | null` (frontend sends `"stpignn"`; if omitted, backend checks `TOXICITY_ROUTE_MODEL`, defaulting to `"persistence"`)
  - `commuter_counts` *(optional)*: `Record<"jogger" | "cyclist" | "two_wheeler" | "car", number> | null` (sent by `EquilibriumPage`)
- **Backend execution flow:**
  1. Acquires the cached UTM road graph (`get_graph()`), refreshed every 60 seconds in a background thread (`_refresh_graph_loop` via `update_graph_toxicity_from_streams(redis_store())`).
  2. Snaps `origin` and `destination` to nearest UTM nodes (`_nearest_node`).
  3. **Pass 1:** Finds up to `k=3` candidate paths (`_candidate_paths`) over an elliptical node corridor (`<= 1.5 * D`) using Dijkstra on inhaled dose and distance-heuristic A* on edge length, ranked by `MODE_ALPHA` (`jogger: 0.75`, `cyclist: 0.60`, `two_wheeler: 0.35`, `car: 0.35`).
  4. **Pass 2:** When `route_model == "stpignn"`, evaluates `predict_route_edge_concentrations()` on the route-local subgraph using `citywide_stpignn_best.pt` and `data/processed/...`. **If ST-PIGNN inference raises an exception, the endpoint falls back to `predict_route_edge_concentrations_persistence()`.** Optionally applies Redis-backed `ScalerStore` linear adjustments (`scaler:<u_v>`).
  5. Recomputes route dose (`compute_path_cost` with mode RMV and speed) and runs Gale-Shapley stable matching (`matcher.gale_shapley.batch_match`) against `route_capacity` limits.
  6. Builds deterministic `route_score` explanations; runs `explain_route_edges_with_integrated_gradients()` **only** when backend env `TOXICITY_INCLUDE_NEURAL_EXPLANATION` is truthy (`1`/`true`/`yes`, default `"0"`).
  7. Persists an audit record via `create_audit()` (`SHA-256` `stake_hash` stored in Redis hash `toxicity:audit_log` and in-memory `_AUDIT_STORE`).
- **Response (`RouteResponse`):**
  - `route`: `[lat, lon][]`
  - `total_cost_w`: `float`
  - `stake_hash`: `string`
  - `stable_corridor_id`: `string`
  - `matching_applied`: `boolean` (`true` when `commuter_counts` is supplied)
  - `simulated_commuter_counts`: `Record<string, number>`
  - `route_capacities`: `Record<string, number>`
  - `candidates`: `RouteCandidate[]` containing `id`, `route`, `edge_toxicities`, `edge_geometries`, `node_ids`, `distance_m`, `travel_time_s`, `mean_concentration_ug_m3`, `dose_ug`, `preference_rank`, `recommended`, and `explanation` (`route_score` + optional `neural_model`).

### `GET /plume`
- **Response:** Pre-serialized JSON (`_plume_json_bytes`) with:
  - `edges`: strided subset up to `6,000` edges (`{ u, v, k, lat, lon, toxicity }`) from the cached graph snapshot.
  - `timestamp`: `"live"`
  - `wake`: GeoJSON `Feature` (`Polygon`) from `gnn/wake_predictor.py` (currently returns a simulated 10-minute wake polygon).
- **Frontend usage:** Polled every 15 seconds by `JourneyRuntime` once a route is active.

### `GET /audit/{stake_hash}`
- **Response:** Looks up `stake_hash` in Redis (`toxicity:audit_log`) and falls back to `_AUDIT_STORE` in memory. Returns `{"valid": true, "route": [...], "env_seed": "...", "timestamp": "...", "meta": {...}}` or `{"valid": false}`.

*(Backend also exposes `GET /_debug_scaler`, which the frontend does not call.)*

## 7. System Layer Separation

| Layer | Process / Technology | Responsibility |
| --- | --- | --- |
| **Frontend (`frontend/`)** | React 18 + Vite + MapLibre | UI state, geocoding, coordinate conversion, map/chart rendering, agent playback, API calls |
| **API & Routing (`router/`)** | FastAPI + Uvicorn + NetworkX + Gale-Shapley | REST API, UTM graph caching, candidate pathfinding, dosimetry, matching, audit hashing |
| **State Transport (`Redis`)** | Redis 7 (`redis://localhost:6379`) | Live streams (`weather:live`, `airquality:live`, `sensors:live`), `scaler:*` hashes, `toxicity:audit_log` |
| **Ingestion (`ingestion/`)** | Async Python worker (`aiohttp`) | Polls Open-Meteo Forecast/AQ and AQICN every 15 min (`INGESTION_REFRESH_MINUTES`) and publishes to Redis |
| **ML & Physics (`gnn/`)** | PyTorch / PyG + physics priors | Stream-driven `PIGNN` edge updates for `/plume` & Pass 1; route-local `STPIGNN` checkpoint inference & optional Captum IG in Pass 2 |

Note that FastAPI can still start and serve `/route` even if Redis is unavailable (falling back to static graph features, persistence baseline if needed, and in-memory `_AUDIT_STORE`), though live stream updates require Redis + the ingestion worker.

## 8. Research Validation vs. Experimental Estimates

- **Station-level evaluation:** Repository evaluations (`docs/MODEL_CARD_STPIGNN.md`, `docs/FINAL_EVALUATION_METHOD.md`, `docs/STPIGNN_BACKTEST_SUMMARY.md`) benchmark ST-PIGNN against the 23 supervised CPCB/KSPCB station nodes (for example, the May 2026 corrected 1-hour holdout MAE of ~19.88 PM2.5 vs. ~52.29 for corrected persistence, while earlier evaluations noted persistence strength and offline per-zone scaler degradation).
- **Road-level estimates (experimental):** Street-edge concentrations away from the 23 stations, simulated wake polygons (`gnn/wake_predictor.py`), and mode-specific inhaled-dose totals are experimental modeled estimates. The frontend does not claim proven real-world health or exposure reduction.
- **Neural explanations:** `candidates[].explanation.neural_model` is `null` unless `TOXICITY_INCLUDE_NEURAL_EXPLANATION=1` is enabled on the backend and confirmed in the API payload.

## 9. Optional Client-Side Integrations

1. **OpenStreetMap Nominatim (`frontend/src/api/geocoder.ts`):** Queries `https://nominatim.openstreetmap.org/search` with `viewbox=77.4,13.2,77.8,12.7&bounded=1` (Bengaluru) and a 500ms input debounce in `LocationInput.tsx`.
2. **Browser Geolocation (`frontend/src/hooks/useGeolocation.ts`):** Uses `navigator.geolocation.getCurrentPosition` for `"Use current location"` and the `LocateFixed` map control.
3. **Google Routes API v2 Baseline (`frontend/src/api/googleRoutes.ts`, `useGoogleBaseline.ts`):** Opt-in when `VITE_GOOGLE_MAPS_ENABLED=true` and `VITE_GOOGLE_MAPS_API_KEY` is provided. Calls `https://routes.googleapis.com/directions/v2:computeRoutes` (`WALK`, `BICYCLE`, `TWO_WHEELER`, `DRIVE`) to compare distance/time on `/insights`. When disabled or on failure, automatically falls back to the shortest-distance candidate returned by `/route`.

