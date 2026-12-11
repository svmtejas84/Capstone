# Integration Guide

## Prerequisites: Data Setup

Before running the live system, prepare training data (one-time setup):

```bash
# Pull historical data (weather, AQ, stations from 2022-2026)
python scripts/pull_weather.py
python scripts/pull_airquality.py
python scripts/pull_stations.py

# Repair gaps and build tensors
python scripts/finalize_data_layer.py  # IDW + station ratios
python scripts/build_graph_tensors.py   # PyTorch graph
python scripts/sync_on_entry.py         # Merge all sources
python scripts/finalize_gnn_assets.py   # Temporal repair + train_mask + PyG Data
```

See [data/README.md](data/README.md) for detailed data processing pipeline.
Training details: [docs/TRAINING_ST_PIGNN.md](docs/TRAINING_ST_PIGNN.md).

## ST-PIGNN Artifacts (Required Before Training)

`scripts/finalize_gnn_assets.py` generates the model-ready files:

- `data/processed/model_input/model_input_node_hourly_features.parquet`
- `data/processed/graph/topology_graph_pyg_inference.pt`

Quick verification:

```bash
python - <<'PY'
import torch
data = torch.load('data/processed/graph/topology_graph_pyg_inference.pt', weights_only=False)
data.validate(raise_on_error=True)
print('train_mask_true_count=', int(data.train_mask.sum().item()))
print('isolated_nodes=', data.has_isolated_nodes())
print('self_loops=', data.has_self_loops())
PY
```

Expected: `train_mask_true_count=23`, `isolated_nodes=False`, `self_loops=False`.

## Local Run (Live API)

1. Create environment file:
   - `cp .env.example .env`
2. Add your AQICN token in `.env`.
3. Start Redis:
   - `redis-server`
4. Start ingestion worker:
   - `python -m ingestion.ingestor`
5. Start API:
   - `uvicorn router.api.main:app --reload`

## Runtime Expectations

- Ingestion continuously publishes to:
  - `weather:live`
  - `airquality:live`
  - `sensors:live`
- Router endpoints derive current state from these streams.

## Health Checks

- API health endpoint:
  - `GET /health`
- Stream checks:
  - `XLEN weather:live`
  - `XLEN airquality:live`
  - `XLEN sensors:live`

## Docker Notes

If using compose, run Redis + API + ingestion as separate services. Keep `.env` mounted or injected into ingestion and API services.

## Troubleshooting

- No stream data:
  - verify Redis is reachable from worker.
  - verify internet access from worker host.
- Empty plume response:
  - confirm ingestion is running and publishing.
- Route response missing expected weights:
  - confirm stream data exists and contains recent timestamp.

## Frontend Local Setup and Backend Integration

The React + Vite frontend in `frontend/` connects to the FastAPI backend over HTTP REST (`GET /health`, `GET /plume`, `POST /route`, `GET /audit/{stake_hash}`). See [frontend/docs/README.md](frontend/docs/README.md) and [frontend/docs/FRONTEND_ARCHITECTURE.md](frontend/docs/FRONTEND_ARCHITECTURE.md) for frontend internals.

### 1. Backend Prerequisites and Startup

1. **Python environment & root `.env`** (Python `>=3.11` required per `pyproject.toml`):
   - **Windows PowerShell:**
     ```powershell
     Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
     ./windows_setup/setup_windows.ps1 -InstallDev
     .\.venv\Scripts\Activate.ps1
     ```
     *(If `.env` does not exist yet, copy `.env.example` to `.env` and add `AQICN_TOKEN`, `REDIS_URL=redis://localhost:6379`, and `FRONTEND_ORIGIN=http://127.0.0.1:5173` if accessing Vite via `127.0.0.1`.)*
   - **Linux / macOS:**
     ```bash
     python -m venv .venv
     source .venv/bin/activate
     pip install -e .
     cp .env.example .env
     ```
2. **Start Redis** (required for live streams `weather:live`, `airquality:live`, `sensors:live`, and Redis-backed audit persistence):
   - **Windows PowerShell** (using Docker or local Redis / WSL):
     ```powershell
     docker run --rm -p 6379:6379 redis:7-alpine
     # or, if Redis is installed locally / in WSL:
     redis-server
     ```
   - **Linux / macOS:**
     ```bash
     redis-server
     ```
3. **Start the Ingestion Worker** (optional for static routing, required for live weather/AQ/sensor stream updates):
   - **Windows PowerShell / Linux / macOS** (with `.venv` activated):
     ```bash
     python -m ingestion.ingestor
     ```
4. **Start FastAPI** (in another terminal with `.venv` activated):
   - **Windows PowerShell:**
     ```powershell
     .\.venv\Scripts\Activate.ps1
     uvicorn router.api.main:app --host 127.0.0.1 --port 8000 --reload
     ```
   - **Linux / macOS:**
     ```bash
     source .venv/bin/activate
     uvicorn router.api.main:app --host 127.0.0.1 --port 8000 --reload
     ```
   *(Optional: set `TOXICITY_INCLUDE_NEURAL_EXPLANATION=1` before starting `uvicorn` to compute Captum Integrated Gradients explanations in `POST /route` responses.)*

### 2. Frontend Environment, Installation, and Startup

1. **Configure `frontend/.env`** from `frontend/.env.example`:
   - **Windows PowerShell:**
     ```powershell
     cd frontend
     Copy-Item .env.example .env
     ```
   - **Linux / macOS:**
     ```bash
     cd frontend
     cp .env.example .env
     ```
   Ensure `VITE_API_BASE_URL` points to the running FastAPI server:
   ```env
   VITE_API_BASE_URL=http://127.0.0.1:8000
   ```
2. **Install dependencies and start Vite** (requires Node.js 18+ / 20+):
   ```powershell
   npm ci
   npm run dev
   ```
   `frontend/vite.config.ts` binds strictly to `http://127.0.0.1:5173` (`strictPort: true`).

### 3. CORS Configuration

`router/api/main.py` configures `CORSMiddleware` with:
- `allow_origins=[settings.frontend_origin, "http://127.0.0.1:5173"]`
- `allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]`

`settings.frontend_origin` defaults to `http://localhost:5173` (`FRONTEND_ORIGIN` in root `.env`). Both `http://127.0.0.1:5173` and `http://localhost:5173` are allowed by default; if you serve the frontend from any other host or port, update `FRONTEND_ORIGIN` in the root `.env` and restart FastAPI.

### 4. Verify the Frontend–Backend Connection

1. **Check FastAPI directly:**
   - **Windows PowerShell:**
     ```powershell
     Invoke-RestMethod http://127.0.0.1:8000/health
     ```
   - **Linux / macOS:**
     ```bash
     curl http://127.0.0.1:8000/health
     ```
   Expected response: `{"status":"ok"}`.
2. **Check in the browser (`http://127.0.0.1:5173`):**
   - Look at the top navigation bar (`TopNav`): a green status dot (`Routing online` tooltip) confirms `GET /health` succeeded. A red dot (`Routing offline`) indicates the frontend could not reach `VITE_API_BASE_URL`.
   - Open `/navigate`, select an origin and destination in Bengaluru, and click **Plan Safer Route**. Verify `POST /route` returns HTTP `200` in browser DevTools and renders candidate metrics + `stake_hash`.
   - After planning a route, open `/environment` to confirm `GET /plume` populates `AirPulse` and map layers, or open `/audit` to verify the route's `stake_hash` via `GET /audit/{stake_hash}`.

### 5. Troubleshooting Failed API Requests

- **`Network error: cannot reach backend at http://127.0.0.1:8000`:** Confirm `uvicorn` is running on port `8000`, verify `VITE_API_BASE_URL` in `frontend/.env`, and restart `npm run dev` after editing `.env`.
- **Browser CORS error (`Access-Control-Allow-Origin` missing):** Confirm the browser URL origin (`http://127.0.0.1:5173` or `http://localhost:5173`) matches `http://127.0.0.1:5173` or `FRONTEND_ORIGIN` in root `.env`.
- **`500 Internal Server Error` on `/plume` or `/route` immediately after startup:** Wait for `start_graph_refresh_worker()` to finish building the initial graph snapshot and verify `data/graphs/bangalore_utm.graphml` exists.
- **`POST /route` returns routes without ST-PIGNN neural explanations:** `TOXICITY_INCLUDE_NEURAL_EXPLANATION` defaults to `0` on the backend, and ST-PIGNN inference falls back to persistence if `citywide_stpignn_best.pt` or `data/processed/...` assets are absent.
- **`GET /audit/{stake_hash}` returns `NOT VERIFIED` after backend restart:** Audit records are persisted in Redis (`toxicity:audit_log`) and in memory (`_AUDIT_STORE`). If Redis was not running when the route was created, restarting FastAPI clears in-memory audit records.
