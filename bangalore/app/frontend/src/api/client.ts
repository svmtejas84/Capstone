/* ============================================================
   API CLIENT — typed interface to the Bengaluru FastAPI backend
   (bangalore/router/api/routes.py). In development Vite proxies
   /api/* to http://127.0.0.1:8000, so the browser only ever talks
   to its own origin. The Android app calls the server the user set
   in Settings (see lib/platform.ts).
   ============================================================ */
import { apiBase, isNative } from '../lib/platform';
import { sessionExpired, sessionToken, type Account } from '../lib/auth';

/* ── Request types ── */

export type TransportMode = 'jogger' | 'cyclist' | 'two_wheeler' | 'car';
export type RouteModel = 'stpignn' | 'persistence' | 'stream';

export interface RouteRequest {
  origin: [number, number];        // [lat, lon]
  destination: [number, number];   // [lat, lon]
  mode: TransportMode;
  departure_time?: string | null;
  route_model?: RouteModel | null;
  commuter_counts?: Record<TransportMode, number> | null;
}

/* ── Data provenance ── */

export interface DataSource {
  id: string;
  name: string;
  url: string;
  kind: 'ground' | 'model' | 'weather' | string;
  status: 'ok' | 'empty' | 'skipped' | 'error' | 'pending' | string;
  detail: string;
  points: number;
  fetched_at: string | null;
  latest_observation: string | null;
}

export interface Weather {
  wind_speed_10m: number | null;
  wind_direction_10m: number | null;
  wind_gusts_10m?: number | null;
  temperature_2m: number | null;
  relative_humidity_2m: number | null;
  surface_pressure?: number | null;
  source: string;
  observed_at: string | null;
}

export type DataMode = 'live' | 'model-only' | 'cached' | 'offline';

export interface DataStatus {
  mode: DataMode;
  fetched_at: string | null;
  last_attempt_at: string | null;
  next_refresh_at: string | null;
  refresh_minutes: number | null;
  notice: string | null;
  city_pm25: number | null;
  weather: Weather | null;
  sources: DataSource[];
  ground_points: number;
  model_points: number;
}

export interface ExposureModel {
  name: string;
  pollutant: string;
  unit: string;
  ground_points: number;
  model_points: number;
  wind_speed_ms: number;
  wind_direction_deg: number;
  road_increment: Record<string, number>;
  city_median_ug_m3: number;
}

/* ── Route response ── */

export interface RouteScoreExplanation {
  base_score: number;
  dose_contribution: number;
  distance_contribution: number;
  final_score: number;
}

export interface NeuralModelExplanation {
  available: boolean;
  method: string;
  target: string;
  feature_attributions: Record<string, number>;
  reason: string | null;
}

export interface RouteExplanation {
  route_score: RouteScoreExplanation;
  neural_model: NeuralModelExplanation | null;
}

export interface RouteCandidate {
  id: string;
  label: string;
  route: [number, number][];       // [lat, lon][]
  edge_toxicities: number[];       // PM2.5 ug/m3 per segment
  edge_geometries?: [number, number][][];
  node_ids: number[];
  distance_m: number;
  travel_time_s: number;
  mean_concentration_ug_m3: number;
  max_concentration_ug_m3: number;
  dose_ug: number;
  dose_vs_fastest_pct: number | null;
  time_above_limit_share: number;
  elevation_gain_m: number;
  capacity: number;
  assigned: Partial<Record<TransportMode, number>>;
  preference_rank: number;
  recommended: boolean;
  explanation: RouteExplanation;
}

export interface RouteResponse {
  route: [number, number][];
  total_cost_w: number;
  stake_hash: string;
  stable_corridor_id: string;
  matching_applied: boolean;
  simulated_commuter_counts: Record<string, number>;
  route_capacities: Record<string, number>;
  unassigned_commuters: number;
  candidates: RouteCandidate[];
  snap_distance_m: { origin?: number; destination?: number };
  compute_ms: number;
  data: DataStatus;
  model: ExposureModel;
  cohort_note?: string | null;
}

/* ── Plume / live air ── */

export interface PlumeEdge {
  u: number;
  v: number;
  k: number;
  lat: number;
  lon: number;
  toxicity: number;
}

export interface StationPoint {
  id: string;
  name: string;
  lat: number;
  lon: number;
  pm25: number;
  no2?: number | null;
  pm10?: number | null;
  aqi?: number | null;
  source: string;
  kind: 'ground' | 'model' | string;
  observed_at: string | null;
}

export interface WakePolygonGeometry {
  type: 'Polygon';
  coordinates: number[][][];
}

export interface WakeFeature {
  type: 'Feature';
  geometry: WakePolygonGeometry | null;
  properties?: {
    label?: string;
    source_pm25?: number;
    horizon_minutes?: number;
    bearing_deg?: number;
    reach_m?: number;
    wind_speed_ms?: number;
  };
}

export type WakePayload = WakeFeature | WakePolygonGeometry | number[][] | null;

export interface PlumeResponse {
  edges: PlumeEdge[];
  stations: StationPoint[];
  timestamp: string | null;
  wake: WakePayload;
  data: DataStatus;
  model: ExposureModel;
}

export interface NetworkAirResponse {
  classes: string[];
  fields: string[];
  segments: [number, number, number, number, number, number][];
  truncated: boolean;
  fetched_at: string | null;
}

/* ── Audit ── */

export interface AuditResponse {
  valid: boolean;
  found?: boolean;
  reason?: string | null;
  recomputed_hash?: string;
  stored_in?: string;
  route?: [number, number][];
  env_seed?: string;
  timestamp?: string;
  meta?: Record<string, unknown>;
}

export interface AuditSummary {
  stake_hash: string;
  timestamp: string;
  mode: TransportMode | null;
  label: string | null;
  dose_ug: number | null;
  points: number;
}

/* ── Health / meta ── */

export interface HealthResponse {
  status: string;
  city: string;
  road_nodes: number;
  road_arcs: number;
  data_mode: DataMode;
  data_fetched_at: string | null;
}

export interface GeocodeResult {
  display_name: string;
  lat: number | null;               // null for a Google suggestion until it is resolved
  lon: number | null;
  name?: string;
  secondary?: string | null;
  place_id?: string | null;
  source?: string;
}

export interface Place { display_name: string; lat: number; lon: number; source?: string; place_id?: string | null }

/* ── Error wrapper ── */

export class ApiError extends Error {
  constructor(message: string, public status: number, public body?: unknown) {
    super(message);
    this.name = 'ApiError';
  }
}

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const base = apiBase();
  if (!base) throw new ApiError('Set the Fudge Routing server in Settings first.', 0);
  const url = `${base}${path}`;
  let response: Response;
  try {
    const token = sessionToken();
    response = await fetch(url, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...options?.headers },
    });
  } catch {
    throw new ApiError(isNative()
      ? `Cannot reach the server at ${base.replace(/\/api$/, '')}. Is ./start.sh --lan running, and is the phone on the same Wi-Fi?`
      : 'Cannot reach the routing service. Is the backend running?', 0);
  }

  if (!response.ok) {
    let body: unknown;
    try {
      body = await response.json();
    } catch {
      body = await response.text().catch(() => null);
    }
    const detail = (body as { detail?: unknown } | null)?.detail;
    if (response.status === 401 && path.startsWith('/auth/me')) sessionExpired();
    throw new ApiError(typeof detail === 'string' ? detail : `API error ${response.status}`, response.status, body);
  }
  return response.json() as Promise<T>;
}

/* ── API functions ── */

export const getHealth = () => apiFetch<HealthResponse>('/health');
export const getMeta = () => apiFetch<{ place_search?: 'google' | 'osm'; [k: string]: unknown }>('/meta');
export const getDataStatus = () => apiFetch<DataStatus>('/data/status');
export const refreshData = () => apiFetch<DataStatus>('/data/refresh', { method: 'POST' });
export const getPlume = () => apiFetch<PlumeResponse>('/plume');
export const getNetworkAir = (bbox?: [number, number, number, number]) =>
  apiFetch<NetworkAirResponse>(bbox ? `/network/air?bbox=${bbox.map(v => v.toFixed(5)).join(',')}` : '/network/air');
export const postRoute = (request: RouteRequest) =>
  apiFetch<RouteResponse>('/route', { method: 'POST', body: JSON.stringify(request) });
export const getAudit = (stakeHash: string) => apiFetch<AuditResponse>(`/audit/${encodeURIComponent(stakeHash)}`);
export const getRecentAudits = (limit = 10) => apiFetch<{ records: AuditSummary[] }>(`/audit?limit=${limit}`);
export const geocode = (q: string, session?: string, near?: [number, number] | null) =>
  apiFetch<{ results: GeocodeResult[]; provider: 'google' | 'osm'; notice?: string }>(
    `/geocode?q=${encodeURIComponent(q)}${session ? `&session=${session}` : ''}${near ? `&lat=${near[0]}&lon=${near[1]}` : ''}`);
export const geocodePlace = (placeId: string, session?: string) =>
  apiFetch<Place>(`/geocode/place/${encodeURIComponent(placeId)}${session ? `?session=${session}` : ''}`);
export const reverseGeocode = (lat: number, lon: number) =>
  apiFetch<Place>(`/geocode/reverse?lat=${lat.toFixed(6)}&lon=${lon.toFixed(6)}`);

/* ── Recorded trips and Strava ── */

export interface TrackPoint { lat: number; lon: number; t: number; alt?: number | null }

export interface TrackExposure {
  mode: string;
  points: number;
  matched_share: number;
  distance_m: number;
  duration_s: number;
  mean_concentration_ug_m3: number;
  max_concentration_ug_m3: number;
  time_above_limit_share: number;
  dose_ug: number;
  rmv_m3_per_h: number;
  segments: [[number, number], [number, number], number][];
}

export interface StravaStatus {
  configured: boolean;
  connected: boolean;
  athlete: { id: number | null; name: string | null; city: string | null; profile: string | null } | null;
  scope: string | null;
  mobile_redirect: string;
}

export interface StravaActivity {
  id: number;
  name: string;
  sport_type: string;
  start_date: string;
  distance_m: number;
  moving_time_s: number;
  has_map: boolean;
  url: string;
}

export interface StravaUpload {
  upload_id: number;
  status: string;
  error: string | null;
  activity_id: number | null;
  sport_type?: string;
  url?: string;
}

export const postTrackExposure = (mode: TransportMode, points: TrackPoint[]) =>
  apiFetch<TrackExposure>('/exposure/track', { method: 'POST', body: JSON.stringify({ mode, points }) });
export const getStravaStatus = () => apiFetch<StravaStatus>('/integrations/strava/status');
export const getStravaAuthorizeUrl = (redirectUri: string, mobile: boolean) =>
  apiFetch<{ url: string }>(`/integrations/strava/authorize?redirect_uri=${encodeURIComponent(redirectUri)}&mobile=${mobile}`);
export const postStravaExchange = (code: string, scope: string | null) =>
  apiFetch<StravaStatus>('/integrations/strava/exchange', { method: 'POST', body: JSON.stringify({ code, scope }) });
export const postStravaDisconnect = () => apiFetch<StravaStatus>('/integrations/strava/disconnect', { method: 'POST' });
export const postStravaUpload = (body: { name: string; description: string; mode: TransportMode; points: TrackPoint[] }) =>
  apiFetch<StravaUpload>('/integrations/strava/upload', { method: 'POST', body: JSON.stringify(body) });
export const getStravaUpload = (id: number, sportType?: string) =>
  apiFetch<StravaUpload>(`/integrations/strava/uploads/${id}${sportType ? `?sport_type=${sportType}` : ''}`);
export const getStravaActivities = () => apiFetch<{ activities: StravaActivity[] }>('/integrations/strava/activities');
export const getStravaActivityExposure = (id: number) =>
  apiFetch<{ activity: StravaActivity; exposure: TrackExposure }>(`/integrations/strava/activities/${id}/exposure`);

/* ── Accounts (Sign in with Google) ── */

export interface ServerTrip { name: string; mode: TransportMode; start: number; end: number; distance_m: number; dose_ug: number; mean_pm25: number | null; simulated: boolean }

export const getAuthConfig = () => apiFetch<{ google_client_id: string | null; enabled: boolean }>('/auth/config');
export const postGoogleSignIn = (idToken: string) =>
  apiFetch<{ token: string; user: Account }>('/auth/google', { method: 'POST', body: JSON.stringify({ id_token: idToken }) });
export const getMe = () => apiFetch<Account>('/auth/me');
export const deleteMe = () => apiFetch<{ deleted: boolean }>('/auth/me', { method: 'DELETE' });
export const getServerTrips = () => apiFetch<{ trips: ServerTrip[] }>('/trips');
export const postServerTrip = (trip: ServerTrip) => apiFetch<{ saved: boolean; trips: number }>('/trips', { method: 'POST', body: JSON.stringify(trip) });
