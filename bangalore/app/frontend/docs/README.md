# Urban Toxicity Navigation — Frontend

Web client for **Urban Toxicity Navigation (Bengaluru v1)**, a React + TypeScript + MapLibre GL single-page application that connects to the FastAPI routing and air-quality backend.

> **Research vs. Experimental Notice:** Historical ST-PIGNN forecasting evaluations in this repository are conducted against 23 supervised CPCB/KSPCB monitoring station nodes, whereas road-segment concentrations, predicted pollution wakes, and inhaled-dose metrics across the broader street network are experimental model and physics-based estimates. The UI does not represent clinically proven real-world exposure reduction.

## Tech Stack (Verified from `frontend/package.json`)

| Package | Version | Role |
| --- | --- | --- |
| `react` / `react-dom` | `^18.3.1` | UI rendering (`ReactDOM.createRoot`, `StrictMode`) |
| `react-router-dom` | `^6.28.0` | Client-side routing (`BrowserRouter`) |
| `maplibre-gl` | `^4.7.1` | Interactive vector/GeoJSON map rendering |
| `recharts` | `^2.14.1` | Scatter and bar charts on Insights |
| `lucide-react` | `^0.460.0` | UI icons |
| `motion` | `^11.15.0` | Listed in dependencies (unused in current components) |
| `typescript` | `~5.6.2` | Static type checking (`tsc -b`) |
| `vite` / `@vitejs/plugin-react` | `^6.0.0` / `^4.3.4` | Dev server (`127.0.0.1:5173`) and bundler |
| `eslint` / `typescript-eslint` | `^9.13.0` / `^8.11.0` | Linting (`eslint .`) |
| `playwright` | `^1.62.1` | Browser verification script (`frontend/test_frontend.js`) |

A lockfile (`frontend/package-lock.json`, `lockfileVersion: 3`) is committed for deterministic installs.

## Folder Structure

```text
frontend/
├── .env.example                 # Safe environment variable template
├── index.html                   # App shell HTML + Google Fonts (Inter, Manrope)
├── package.json                 # Dependencies and npm scripts
├── package-lock.json            # Deterministic dependency lockfile
├── tsconfig.json                # TypeScript config (includes src/)
├── vite.config.ts               # Vite dev server (127.0.0.1:5173, strictPort: true)
├── test_frontend.js             # Playwright verification script
├── docs/
│   ├── README.md                # Frontend guide (this file)
│   └── FRONTEND_ARCHITECTURE.md # Component, state, map, and API architecture
├── public/
│   ├── favicon.svg
│   ├── hero-bangalore.webp
│   └── icons.svg
└── src/
    ├── App.tsx                  # Providers + route definitions
    ├── main.tsx                 # Active React entrypoint
    ├── vite-env.d.ts            # Vite env type declarations
    ├── api/
    │   ├── client.ts            # Typed FastAPI client (/health, /plume, /route, /audit/{hash})
    │   ├── geocoder.ts          # OpenStreetMap Nominatim search (bounded to Bengaluru)
    │   └── googleRoutes.ts      # Optional Google Routes API v2 baseline client
    ├── context/
    │   ├── JourneyContext.tsx   # React wrapper over JourneyRuntime (useSyncExternalStore)
    │   └── ThemeProvider.tsx    # Dark/light theme state + MapLibre style selection
    ├── runtime/
    │   └── JourneyRuntime.ts    # In-memory singleton for routing, 15s plume polling, agent sim, equilibrium
    ├── hooks/
    │   ├── useBackendHealth.ts  # One-time mount check against GET /health
    │   ├── useGeolocation.ts    # Browser navigator.geolocation wrapper
    │   ├── useGoogleBaseline.ts # Optional Google Routes baseline with shortest-candidate fallback
    │   ├── useMapState.ts       # MapLibre instance ref and responsive fitBounds helper
    │   ├── usePlumeStream.ts    # Selector hook for liveAir state
    │   └── useRouteResult.ts    # Selector + action hook for routing state
    ├── lib/
    │   ├── constants.ts         # Bengaluru center, mode labels, toxicity color helpers
    │   ├── formatters.ts        # Distance, travel time, concentration, dose formatters
    │   ├── geo.ts               # [lat, lon] <-> [lon, lat] transforms and bounding boxes
    │   ├── plume.ts             # GeoJSON/legacy wake ring normalization + point-in-polygon check
    │   ├── routeComparison.ts   # Recommended vs highest-dose candidate comparison helper
    │   └── routeMetrics.ts      # RouteResponse validator and unused STORAGE_KEY constant
    ├── pages/                   # Implemented route pages (see below)
    ├── components/
    │   ├── layout/              # AppShell, TopNav, Footer, ThemeToggle
    │   ├── map/                 # NavigationMap, RouteLayer, PollutionLayer, WakeLayer, MapControls, MapLegend
    │   ├── routing/             # RoutePlanner, LocationInput, ModeSelector, RouteResultPanel, RouteCandidateCard, RouteComparison, RouteMetrics
    │   ├── environment/         # LiveAirMap, AirPulse, PollutionLegend, WakeAlert
    │   ├── equilibrium/         # EquilibriumPanel, CommuterControls, CorridorCapacityChart
    │   ├── insights/            # ExposureSummary, RouteTradeoffChart, CandidateComparisonChart, RouteScoreBreakdown, NeuralExplanation
    │   ├── audit/               # AuditPanel, AuditVerification
    │   ├── common/              # MapErrorBoundary, EmptyState, ErrorState, LoadingState, Metric, SectionHeader, StatusBadge, Tooltip
    │   └── AgentSim.tsx         # Simulated commuter progress & wake warning widget
    └── styles/
        ├── tokens.css           # Dark/light CSS custom properties, typography, spacing, z-index
        ├── index.css            # Global reset, container, editorial grid, MapLibre theme overrides
        └── map.css              # Auxiliary map container/popup styles
```

> Note: Unused Vite starter files (`src/main.ts`, `src/counter.ts`, `src/style.css`, `src/assets/*`, and empty stubs under `src/components/home/`) remain in the repository but are not imported by `src/main.tsx`.

## Implemented Pages & Routes

| Route | Component | Responsibility |
| --- | --- | --- |
| `/` | `HomePage` | Editorial landing page introducing inhaled-dose routing, static SVG corridor illustration, static edge-count/status display, methodology link, and CTAs to `/navigate` and `/environment`. |
| `/navigate` | `NavigatePage` | Full-viewport `NavigationMap` with floating `RoutePlanner` (origin/destination search via Nominatim or browser geolocation, origin/destination swap, transport mode selector for `jogger`, `cyclist`, `two_wheeler`, `car`) and `RouteResultPanel` showing candidate metrics, `stake_hash` prefix, expandable alternatives, and a link to `/insights`. |
| `/environment` | `EnvironmentPage` | Full-viewport `LiveAirMap` displaying `/plume` edge toxicity circles, the predicted wake polygon, and the active route overlay, with layer visibility toggles, `AirPulse` summary stats, `WakeAlert`, `PollutionLegend`, and `AgentSim` live playback along the selected corridor. |
| `/insights` | `InsightsPage` | Analytical breakdown of the active route: `ExposureSummary` (recommended vs. shortest-distance candidate), Recharts `RouteTradeoffChart` (distance vs. dose scatter plot), `CandidateComparisonChart` (dose & concentration bar charts), embedded `NavigationMap` with baseline overlay, and expandable `RouteComparison` (`RouteScoreBreakdown`, optional `NeuralExplanation`, baseline comparison table, and link to `/audit?hash=...`). |
| `/equilibrium` | `EquilibriumPage` | Full-viewport `NavigationMap` + `EquilibriumPanel` (`CommuterControls` for simulated `jogger`, `cyclist`, `two_wheeler`, and `car` demand) that submits `commuter_counts` to `POST /route` for Gale-Shapley corridor allocation and renders `CorridorCapacityChart` when `matching_applied` is true. |
| `/audit` | `AuditPage` | Cryptographic audit lookup against `GET /audit/{stake_hash}`. Supports `?hash=<stake_hash>` query parameters, offers a one-click banner for the active session's `stake_hash`, and renders `AuditVerification` (`VERIFIED`/`NOT VERIFIED`, recorded timestamp, first 3 route coordinates, `env_seed`, and `meta`). |
| `/how-it-works` | `HowItWorksPage` | Eight-step visual architecture pipeline (`DATA` -> `INGESTION` -> `REDIS STREAMS` -> `PHYSICS + ST-PIGNN` -> `TOXICITY-AWARE ROUTING` -> `GALE-SHAPLEY` -> `FASTAPI` -> `MAP`). |
| `*` | `NotFoundPage` | 404 fallback view. |

## Feature Highlights

### MapLibre Architecture & Spatial Data (No H3)
- **MapLibre GL (`maplibre-gl`):** `NavigationMap` and `LiveAirMap` initialize centered on Bengaluru (`12.9716°N, 77.5946°E`, zoom `12`), wrapped in `MapErrorBoundary` on `/navigate` and `/environment` so rendering errors do not crash the journey state.
- **No H3 Integration:** H3 hexagonal indexing is **not** used in the frontend. Spatial layers render directly from GeoJSON `FeatureCollection` sources:
  - `RouteLayer`: `LineString` features colored by per-edge toxicity (green/amber/red relative to candidate min/max) with a transparent 20px hit layer for clicking alternate candidates.
  - `PollutionLayer`: `Point` circle layer for `/plume` edges with zoom-interpolated radius and toxicity color interpolation.
  - `WakeLayer`: `Polygon` fill and dashed outline for `plume.wake`.
  - `NavigationMap` baseline overlay: dashed amber `LineString` for the Google Routes or shortest-distance baseline.
- **Coordinate Ordering:** Backend route coordinates use `[lat, lon]`; MapLibre requires `[lon, lat]`. `src/lib/geo.ts` performs the conversion (`toMapCoord`, `routeToGeoJSON`, `boundsFromRoute`). `plume.wake` arrives as GeoJSON `[lon, lat]` and is normalized to `[lat, lon]` in `src/lib/plume.ts` for agent wake-intersection checks before converting back for MapLibre.

### Route Planning & Candidate Visualization
- `RoutePlanner` dispatches `POST /route` with `route_model: 'stpignn'`.
- `RouteResultPanel` displays the selected candidate's distance, travel time, mean concentration (`µg/m³`), and inhaled dose (`µg`), plus the first 8 characters of `stake_hash` and an expandable list of `RouteCandidateCard` items.
- Selecting a candidate updates `selectedCandidateId` and calls `fitBounds` with responsive padding.

### Environment & Live Air Visualization
- `JourneyRuntime` starts polling `GET /plume` every 15 seconds (`POLL_INTERVAL_MS = 15_000`) once a route is planned and simulates an agent traversing the active corridor (`SIMULATION_SPEED_MULTIPLIER = 60`), checking wake polygon intersection via `isPointInPolygon`.
- Visiting `/environment` before planning a route shows `"No toxicity observations available"` in `AirPulse` because polling is initiated upon route creation.

### Insights, Charts & Equilibrium Allocation
- `InsightsPage` uses `recharts` (`ScatterChart` and `BarChart`) to compare candidate distance, inhaled dose, and mean concentration.
- `RouteScoreBreakdown` always shows the deterministic `route_score` decomposition (`base_score`, `dose_contribution`, `distance_contribution`, `final_score`).
- `NeuralExplanation` renders Integrated Gradients `feature_attributions` **only** when `candidates[].explanation.neural_model.available` is `true` in the `/route` response (disabled on the backend unless `TOXICITY_INCLUDE_NEURAL_EXPLANATION=1`). By default, the UI displays `"Neural explanation unavailable for this route candidate."`.
- `EquilibriumPage` lets developers simulate multi-mode commuter cohorts (`0` to `100,000` per mode) and visualizes `route_capacities` vs. `simulated_commuter_counts` via `CorridorCapacityChart`.

### Theme System, Responsive Design & Reusable Components
- **Themes:** `ThemeProvider` toggles `data-theme="light" | "dark"` on `<html>` (persisted in `localStorage` under `utn-theme`, defaulting to `'light'`), swaps CSS tokens in `src/styles/tokens.css`, and switches MapLibre basemap styles (`VITE_MAP_STYLE_URL` override, or `VITE_MAP_STYLE_DARK` / `VITE_MAP_STYLE_LIGHT`, defaulting to OpenFreeMap `dark` and `liberty` styles) while preserving map camera center, zoom, bearing, and pitch.
- **Responsive Layout:** `TopNav` collapses into a full-screen mobile drawer below `900px`. Below `768px`, floating panels on `/navigate`, `/environment`, and `/equilibrium` dock to the bottom `50dvh`/`50vh` of the viewport, and `useMapState` / `NavigationMap` adjust `fitBounds` bottom padding accordingly.
- **Reusable Common Components:** `src/components/common/` includes `MapErrorBoundary` (active on map pages) plus shared UI primitives (`EmptyState`, `ErrorState`, `LoadingState`, `Metric`, `SectionHeader`, `StatusBadge`, `Tooltip`).

## Prerequisites & Installation

- **Node.js & npm:** Node.js 18+ or 20+ (matching `node:20-alpine` in root `docker-compose.yml`) with `npm`.
- **Running Backend:** FastAPI backend accessible at `VITE_API_BASE_URL` (default `http://127.0.0.1:8000`). See [../../INTEGRATION_GUIDE.md](../../INTEGRATION_GUIDE.md).

Install dependencies cleanly from `frontend/`:

```bash
cd frontend
npm ci
```

Use `npm install` instead of `npm ci` only when intentionally modifying dependencies in `package.json`.

## Environment Configuration

Copy the safe template `frontend/.env.example` to `frontend/.env` (never commit `.env` with real keys):

```bash
# Linux / macOS
cp .env.example .env
```

```powershell
# Windows PowerShell
Copy-Item .env.example .env
```

Template values from `frontend/.env.example`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
VITE_MAP_STYLE_URL=

# Optional: Enable Google Routes Baseline Comparison
VITE_GOOGLE_MAPS_ENABLED=false
VITE_GOOGLE_MAPS_API_KEY=
```

| Variable | Required | Default / Behavior |
| --- | --- | --- |
| `VITE_API_BASE_URL` | No | Defaults to `http://127.0.0.1:8000` in `src/api/client.ts` |
| `VITE_MAP_STYLE_URL` | No | Overrides both dark and light MapLibre styles when set |
| `VITE_MAP_STYLE_DARK` / `VITE_MAP_STYLE_LIGHT` | No | Optional theme-specific style URLs in `ThemeProvider.tsx`; default to OpenFreeMap `dark` and `liberty` |
| `VITE_GOOGLE_MAPS_ENABLED` | No | Set to `true` to query Google Routes API v2 for baseline comparison; otherwise uses shortest-distance backend candidate |
| `VITE_GOOGLE_MAPS_API_KEY` | Conditional | Required only when `VITE_GOOGLE_MAPS_ENABLED=true` |

## Running & Building

Start the Vite development server (`http://127.0.0.1:5173`):

```bash
cd frontend
npm run dev
```

Create a production bundle (`tsc -b && vite build`, outputs to `frontend/dist/`):

```bash
cd frontend
npm run build
```

Other package scripts:
- `npm run lint` — runs `eslint .`
- `npm run preview` — serves the production build locally

## Troubleshooting & Common Errors

- **Cannot reach backend (`Network error: cannot reach backend at ...` or red dot in `TopNav`):**
  - Confirm FastAPI is running on port `8000` and `GET http://127.0.0.1:8000/health` returns `{"status":"ok"}`.
  - Verify `VITE_API_BASE_URL` in `frontend/.env` has no typos and restart `npm run dev` after changing `.env`.
- **CORS errors in browser console:**
  - `vite.config.ts` binds to `127.0.0.1:5173`. Backend `CORSMiddleware` allows `settings.frontend_origin` (default `http://localhost:5173`) and `http://127.0.0.1:5173`. If using another host or port, set `FRONTEND_ORIGIN` in the root `.env` and restart FastAPI.
- **Blank map or style load error:**
  - Default basemaps fetch tiles/styles from `tiles.openfreemap.org`. Check network access or set `VITE_MAP_STYLE_URL` to a reachable MapLibre style JSON.
  - WebGL must be enabled in the browser for MapLibre GL; `MapErrorBoundary` catches runtime map initialization failures.
- **Live Air page shows `"No toxicity observations available"`:**
  - `/plume` polling starts in `JourneyRuntime` after planning a route on `/navigate`. Plan a route first, then open `/environment`.
- **Route planning succeeds with fallback values or missing ST-PIGNN neural explanation:**
  - If ST-PIGNN model artifacts (`citywide_stpignn_best.pt` or `data/processed/...`) fail to load on the backend, `/route` silently falls back to the persistence baseline.
  - `NeuralExplanation` remains unavailable until `TOXICITY_INCLUDE_NEURAL_EXPLANATION=1` is set on the backend and `neural_model.available` is `true` in the response.
- **Port `5173` already in use:**
  - `vite.config.ts` sets `strictPort: true`, so Vite exits instead of picking another port. Stop the existing process on port `5173` before running `npm run dev`.

