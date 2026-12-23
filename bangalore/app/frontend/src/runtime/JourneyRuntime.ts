import {
  getPlume,
  PlumeResponse,
  postRoute,
  RouteRequest,
  RouteResponse,
  TransportMode,
} from '../api/client';
import { isPointInPolygon, wakeToLatLonRing } from '../lib/plume';
import { publishDataStatus } from '../hooks/useDataStatus';
import { isValidRouteResponse, STORAGE_KEY } from '../lib/routeMetrics';

export type RouteLocation = { display_name: string; lat: number; lon: number } | null;
export type AgentStatus = 'proceeding' | 'warning' | 'finished';

export interface RoutingState {
  origin: RouteLocation;
  destination: RouteLocation;
  mode: TransportMode;
  data: RouteResponse | null;
  selectedCandidateId: string | null;
  loading: boolean;
  error: string | null;
}

export interface JourneyAgentState {
  route: [number, number][];
  position: [number, number];
  startedAt: number;
  progress: number;
  status: AgentStatus;
  wakeDetected: boolean;
}

export interface LiveAirState {
  data: PlumeResponse | null;
  lastUpdated: number | null;
  status: 'idle' | 'polling' | 'error';
  error: string | null;
  agent: JourneyAgentState | null;
}

export interface EquilibriumState {
  status: 'idle' | 'simulating' | 'complete' | 'error';
  result: RouteResponse | null;
  error: string | null;
}

export interface ActiveJourneyState {
  routing: RoutingState;
  liveAir: LiveAirState;
  equilibrium: EquilibriumState;
}

const POLL_INTERVAL_MS = 60_000;
export const SIMULATION_SPEED_MULTIPLIER = 60; // Configurable speedup factor for the demo

function restoreRouting(): Partial<RoutingState> {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY);
    if (!raw) return {};
    const saved = JSON.parse(raw);
    return {
      origin: saved.origin ?? null,
      destination: saved.destination ?? null,
      mode: saved.mode ?? 'jogger',
      data: isValidRouteResponse(saved.data) ? saved.data : null,
      selectedCandidateId: saved.selectedCandidateId ?? null,
    };
  } catch {
    return {};
  }
}

function makeEmptyState(): ActiveJourneyState {
  return {
    routing: { origin: null, destination: null, mode: 'jogger', data: null, selectedCandidateId: null, loading: false, error: null },
    liveAir: { data: null, lastUpdated: null, status: 'idle', error: null, agent: null },
    equilibrium: { status: 'idle', result: null, error: null },
  };
}

function distanceMeters(a: [number, number], b: [number, number]): number {
  const radius = 6_371_000;
  const toRadians = (degrees: number) => (degrees * Math.PI) / 180;
  const dLat = toRadians(b[0] - a[0]);
  const dLon = toRadians(b[1] - a[1]);
  const latA = toRadians(a[0]);
  const latB = toRadians(b[0]);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(latA) * Math.cos(latB) * Math.sin(dLon / 2) ** 2;
  return 2 * radius * Math.atan2(Math.sqrt(h), Math.sqrt(1 - h));
}

function routeLength(route: [number, number][]): number {
  return route.slice(1).reduce((total, point, index) => total + distanceMeters(route[index], point), 0);
}

function pointAtDistance(route: [number, number][], distance: number): [number, number] {
  let traversed = 0;
  for (let index = 0; index < route.length - 1; index += 1) {
    const start = route[index];
    const end = route[index + 1];
    const segment = distanceMeters(start, end);
    if (traversed + segment >= distance && segment > 0) {
      const ratio = (distance - traversed) / segment;
      return [start[0] + (end[0] - start[0]) * ratio, start[1] + (end[1] - start[1]) * ratio];
    }
    traversed += segment;
  }
  return route[route.length - 1];
}

function speedForMode(mode: TransportMode): number {
  if (mode === 'cyclist') return 6;
  if (mode === 'two_wheeler' || mode === 'car') return 15;
  return 1.4;
}

/** One in-memory authority for an active SPA journey. */
class JourneyRuntime {
  private state: ActiveJourneyState = (() => {
    const s = makeEmptyState();
    return { ...s, routing: { ...s.routing, ...restoreRouting() } };
  })();
  private readonly listeners = new Set<() => void>();
  private pollTimer: number | null = null;
  private agentTimer: number | null = null;
  private plumeRequest: Promise<void> | null = null;
  private equilibriumRequest: Promise<void> | null = null;

  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  getSnapshot = () => this.state;

  private replace(next: ActiveJourneyState) {
    this.state = next;
    try {
      const { origin, destination, mode, data, selectedCandidateId } = next.routing;
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ origin, destination, mode, data, selectedCandidateId }));
    } catch { /* storage full or disabled: the journey simply is not restored */ }
    this.listeners.forEach(listener => listener());
  }

  setOrigin = (origin: RouteLocation) => this.replace({ ...this.state, routing: { ...this.state.routing, origin, error: null } });

  setDestination = (destination: RouteLocation) => this.replace({ ...this.state, routing: { ...this.state.routing, destination, error: null } });

  setMode = (mode: TransportMode) => this.replace({ ...this.state, routing: { ...this.state.routing, mode, error: null } });

  setSelectedCandidateId = (selectedCandidateId: string | null) => this.replace({ ...this.state, routing: { ...this.state.routing, selectedCandidateId } });

  clearJourney = () => {
    this.stopLiveAir();
    this.stopAgent();
    this.replace(makeEmptyState());
  };

  async planRoute(request: RouteRequest): Promise<RouteResponse | null> {
    if (this.state.routing.loading) return null;
    this.replace({ ...this.state, routing: { ...this.state.routing, loading: true, error: null } });
    try {
      const response = await postRoute(request);
      publishDataStatus(response.data);
      const selectedCandidateId = response.stable_corridor_id || response.candidates.find(candidate => candidate.recommended)?.id || response.candidates[0]?.id || null;
      this.stopAgent();
      this.replace({
        ...this.state,
        routing: { ...this.state.routing, data: response, selectedCandidateId, loading: false, error: null },
        equilibrium: { status: 'idle', result: null, error: null },
        liveAir: { ...this.state.liveAir, agent: null },
      });
      this.startAgent(response);
      this.ensureLiveAir();
      return response;
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Unable to plan the route.';
      this.replace({ ...this.state, routing: { ...this.state.routing, loading: false, error: message } });
      return null;
    }
  }

  async runEquilibrium(counts: Record<TransportMode, number>): Promise<void> {
    if (this.equilibriumRequest || !this.state.routing.origin || !this.state.routing.destination) return;
    const { origin, destination, mode } = this.state.routing;
    this.replace({ ...this.state, equilibrium: { ...this.state.equilibrium, status: 'simulating', error: null } });
    this.equilibriumRequest = postRoute({
      origin: [origin.lat, origin.lon], destination: [destination.lat, destination.lon], mode,
      commuter_counts: counts,
    }).then(response => {
      this.replace({ ...this.state, equilibrium: { status: 'complete', result: response, error: null } });
    }).catch((error) => {
      this.replace({ ...this.state, equilibrium: { ...this.state.equilibrium, status: 'error', error: error instanceof Error ? error.message : 'Simulation failed' } });
    }).finally(() => { this.equilibriumRequest = null; });
    await this.equilibriumRequest;
  }

  /** Live Air page: poll the plume even before any route is planned. */
  startLiveAir = () => {
    if (this.pollTimer === null) this.pollTimer = window.setInterval(() => void this.refreshPlume(), POLL_INTERVAL_MS);
    void this.refreshPlume();
  };

  private ensureLiveAir() {
    if (!this.state.routing.data) return;
    if (this.pollTimer === null) this.pollTimer = window.setInterval(() => void this.refreshPlume(), POLL_INTERVAL_MS);
    void this.refreshPlume();
  }

  private stopLiveAir() {
    if (this.pollTimer !== null) window.clearInterval(this.pollTimer);
    this.pollTimer = null;
  }

  private async refreshPlume() {
    if (this.plumeRequest) return;
    this.replace({ ...this.state, liveAir: { ...this.state.liveAir, status: 'polling', error: null } });
    this.plumeRequest = getPlume().then(data => {
      publishDataStatus(data.data);
      this.replace({ ...this.state, liveAir: { ...this.state.liveAir, data, lastUpdated: Date.now(), status: 'idle', error: null } });
      this.tickAgent();
    }).catch(() => {
      this.replace({ ...this.state, liveAir: { ...this.state.liveAir, status: 'error', error: 'Live feed unavailable' } });
    }).finally(() => { this.plumeRequest = null; });
    await this.plumeRequest;
  }

  private startAgent(response: RouteResponse) {
    const candidate = response.candidates.find(item => item.id === response.stable_corridor_id)
      || response.candidates.find(item => item.recommended) || response.candidates[0];
    const validRoute = candidate?.route.filter(point => Number.isFinite(point[0]) && Number.isFinite(point[1])) ?? [];
    if (validRoute.length < 2) return;
    this.replace({
      ...this.state,
      liveAir: { ...this.state.liveAir, agent: { route: validRoute, position: validRoute[0], startedAt: Date.now(), progress: 0, status: 'proceeding', wakeDetected: false } },
    });
    this.agentTimer = window.setInterval(() => this.tickAgent(), 1_000);
  }

  private stopAgent() {
    if (this.agentTimer !== null) window.clearInterval(this.agentTimer);
    this.agentTimer = null;
  }

  private tickAgent() {
    const agent = this.state.liveAir.agent;
    if (!agent || agent.status === 'finished') return;
    const total = routeLength(agent.route);
    if (total <= 0) return;
    const elapsedSeconds = Math.max(0, (Date.now() - agent.startedAt) / 1_000);
    const simulationSeconds = elapsedSeconds * SIMULATION_SPEED_MULTIPLIER;
    const progress = Math.min(1, (simulationSeconds * speedForMode(this.state.routing.mode)) / total);
    const position = pointAtDistance(agent.route, total * progress);
    const wakeDetected = isPointInPolygon(position, wakeToLatLonRing(this.state.liveAir.data?.wake ?? null));
    const status: AgentStatus = progress >= 1 ? 'finished' : wakeDetected ? 'warning' : 'proceeding';
    this.replace({ ...this.state, liveAir: { ...this.state.liveAir, agent: { ...agent, position, progress: progress * 100, status, wakeDetected } } });
    if (status === 'finished') this.stopAgent();
  }
}

export const journeyRuntime = new JourneyRuntime();
