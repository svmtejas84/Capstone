/* ============================================================
   NAVIGATION SESSION — turn-by-turn guidance that keeps the air in mind.

   - Follows the GPS (Capacitor Geolocation; the browser API on the web)
     or a simulated drive along the route.
   - Off the route for two fixes in a row  -> plans again from where you are.
   - Every two minutes, and whenever the air data is refreshed, it asks the
     backend for routes from the current position and switches when one
     would cut the remaining PM2.5 dose by 10% or more.
   - Records the track for the arrival summary, Samsung Health and Strava.
   ============================================================ */
import { Geolocation } from '@capacitor/geolocation';
import { postRoute, RouteCandidate, RouteResponse, TrackPoint, TransportMode } from '../api/client';
import { airAhead, buildGeometry, haversine, LatLon, Maneuver, maneuvers, project, RouteGeometry } from '../lib/navigation';
import { isNative } from '../lib/platform';

export type SessionStatus = 'idle' | 'navigating' | 'rerouting' | 'arrived' | 'error';

export interface NavState {
  status: SessionStatus;
  mode: TransportMode;
  destination: { lat: number; lon: number; name: string } | null;
  preference: string;                 // candidate label to keep, e.g. "Cleanest air"
  candidate: RouteCandidate | null;
  geometry: RouteGeometry | null;
  turns: Maneuver[];
  position: LatLon | null;
  accuracy: number | null;
  heading: number | null;
  speed: number | null;               // m/s
  along: number;
  offRoute: number;
  nextTurn: Maneuver | null;
  distanceToTurn: number;
  remainingM: number;
  remainingS: number;
  pm25Now: number | null;
  pm25PeakAhead: number | null;
  peakIn: number | null;
  doseSoFar: number;                  // ug, live estimate
  plannedDose: number;                // ug, of the original plan
  reroutes: number;
  cleanerSwitches: number;
  notice: { text: string; kind: 'info' | 'good' | 'warn'; at: number } | null;
  startedAt: number | null;
  endedAt: number | null;
  track: (TrackPoint & { acc?: number | null })[];
  simulated: boolean;
  lastCheckAt: number | null;
  dataStamp: string | null;
  error: string | null;
}

// Breathing rate by mode (m3/h), matching shared/physics_config.py.
const RMV: Record<TransportMode, number> = { jogger: 1.2, cyclist: 3.5, two_wheeler: 0.6, car: 0.6 };
const SIM_SPEED: Record<TransportMode, number> = { jogger: 1.5, cyclist: 4.5, two_wheeler: 8.5, car: 9.5 };
const OFF_ROUTE_M = 35;
const ARRIVE_M = 30;
const CHECK_EVERY_MS = 120_000;
const CLEANER_GAIN = 0.10;

type Listener = () => void;

function empty(): NavState {
  return {
    status: 'idle', mode: 'jogger', destination: null, preference: 'Cleanest air', candidate: null, geometry: null, turns: [],
    position: null, accuracy: null, heading: null, speed: null, along: 0, offRoute: 0, nextTurn: null, distanceToTurn: 0,
    remainingM: 0, remainingS: 0, pm25Now: null, pm25PeakAhead: null, peakIn: null, doseSoFar: 0, plannedDose: 0,
    reroutes: 0, cleanerSwitches: 0, notice: null, startedAt: null, endedAt: null, track: [], simulated: false,
    lastCheckAt: null, dataStamp: null, error: null,
  };
}

function pick(resp: RouteResponse, preference: string): RouteCandidate | null {
  return resp.candidates.find(c => c.label === preference)
    ?? resp.candidates.find(c => c.id === resp.stable_corridor_id)
    ?? resp.candidates[0] ?? null;
}

/** Dose still ahead on a candidate, from the metre `along` onwards (proportional to concentration x length). */
function remainingDose(c: RouteCandidate, g: RouteGeometry, along: number): number {
  let total = 0, ahead = 0;
  for (let i = 0; i < g.segConc.length; i++) {
    const len = g.cum[i + 1] - g.cum[i];
    const w = g.segConc[i] * len;
    total += w;
    if (g.cum[i + 1] > along) ahead += w * Math.min(1, (g.cum[i + 1] - along) / (len || 1));
  }
  return total > 0 ? c.dose_ug * (ahead / total) : 0;
}

class NavigationSession {
  private state: NavState = empty();
  private listeners = new Set<Listener>();
  private watchId: string | null = null;
  private webWatch: number | null = null;
  private simTimer: number | null = null;
  private checkTimer: number | null = null;
  private offCount = 0;
  private lastFixAt = 0;
  private busy = false;
  private lastRerouteAt = 0;

  subscribe = (l: Listener) => { this.listeners.add(l); return () => { this.listeners.delete(l); }; };
  getSnapshot = () => this.state;

  private set(patch: Partial<NavState>) {
    this.state = { ...this.state, ...patch };
    this.listeners.forEach(l => l());
  }

  private notify(text: string, kind: 'info' | 'good' | 'warn' = 'info') {
    this.set({ notice: { text, kind, at: Date.now() } });
  }

  /** Start guidance on a candidate that was already planned (from the Directions screen). */
  async start(opts: { candidate: RouteCandidate; mode: TransportMode; destination: { lat: number; lon: number; name: string }; simulate?: boolean; dataStamp?: string | null }) {
    this.stop(false);
    const geometry = buildGeometry(opts.candidate.route, opts.candidate.edge_toxicities);
    this.state = {
      ...empty(),
      status: 'navigating', mode: opts.mode, destination: opts.destination, preference: opts.candidate.label || 'Cleanest air',
      candidate: opts.candidate, geometry, turns: maneuvers(geometry), plannedDose: opts.candidate.dose_ug,
      remainingM: geometry.length, remainingS: opts.candidate.travel_time_s, startedAt: Date.now(),
      simulated: !!opts.simulate, dataStamp: opts.dataStamp ?? null, position: opts.candidate.route[0],
    };
    this.listeners.forEach(l => l());
    if (opts.simulate) this.startSimulation();
    else await this.startGps();
    this.checkTimer = window.setInterval(() => { void this.checkForCleaner('timer'); }, CHECK_EVERY_MS);
  }

  /** Plan from the current location to a destination and start. */
  async startFromHere(opts: { destination: { lat: number; lon: number; name: string }; mode: TransportMode; preference: string; simulateFrom?: LatLon }) {
    const here = opts.simulateFrom ?? await this.currentPosition();
    const resp = await postRoute({ origin: here, destination: [opts.destination.lat, opts.destination.lon], mode: opts.mode });
    const c = pick(resp, opts.preference);
    if (!c) throw new Error('No route found.');
    await this.start({ candidate: c, mode: opts.mode, destination: opts.destination, simulate: !!opts.simulateFrom, dataStamp: resp.data.fetched_at });
    this.set({ preference: opts.preference });
  }

  async currentPosition(): Promise<LatLon> {
    if (isNative()) {
      const perm = await Geolocation.checkPermissions().catch(() => null);
      if (!perm || perm.location !== 'granted') await Geolocation.requestPermissions();
      const p = await Geolocation.getCurrentPosition({ enableHighAccuracy: true, timeout: 15000 });
      return [p.coords.latitude, p.coords.longitude];
    }
    return new Promise((resolve, reject) => {
      if (!navigator.geolocation) return reject(new Error('This browser has no location access.'));
      navigator.geolocation.getCurrentPosition(p => resolve([p.coords.latitude, p.coords.longitude]),
        e => reject(new Error(e.code === e.PERMISSION_DENIED ? 'Location permission was denied.' : 'Could not get your location.')),
        { enableHighAccuracy: true, timeout: 15000 });
    });
  }

  private async startGps() {
    const onFix = (lat: number, lon: number, acc: number | null, heading: number | null, speed: number | null, alt: number | null, t: number) =>
      this.onFix([lat, lon], acc, heading, speed, alt, t);
    try {
      if (isNative()) {
        const perm = await Geolocation.checkPermissions();
        if (perm.location !== 'granted') {
          const req = await Geolocation.requestPermissions();
          if (req.location !== 'granted') throw new Error('Location permission is needed for navigation.');
        }
        this.watchId = await Geolocation.watchPosition({ enableHighAccuracy: true, timeout: 20000, maximumAge: 1000 }, (p, err) => {
          if (err || !p) return;
          onFix(p.coords.latitude, p.coords.longitude, p.coords.accuracy, p.coords.heading ?? null, p.coords.speed ?? null, p.coords.altitude ?? null, p.timestamp);
        });
      } else {
        if (!navigator.geolocation) throw new Error('This browser has no location access. Try "Simulate drive".');
        this.webWatch = navigator.geolocation.watchPosition(
          p => onFix(p.coords.latitude, p.coords.longitude, p.coords.accuracy, p.coords.heading, p.coords.speed, p.coords.altitude, p.timestamp),
          e => this.set({ error: e.code === e.PERMISSION_DENIED ? 'Location permission was denied.' : 'Waiting for GPS…' }),
          { enableHighAccuracy: true, maximumAge: 1000, timeout: 20000 });
      }
    } catch (e) {
      this.set({ status: 'error', error: e instanceof Error ? e.message : 'Location is unavailable.' });
    }
  }

  private startSimulation() {
    const tickMs = 1000;
    let along = 0;
    let routeId = this.state.candidate?.id;
    this.simTimer = window.setInterval(() => {
      const g = this.state.geometry;
      if (!g) return;
      if (this.state.candidate?.id !== routeId) { routeId = this.state.candidate?.id; along = 0; } // rerouted from here
      const speed = SIM_SPEED[this.state.mode] * 3; // 3x real time so a demo doesn't take all day
      along = Math.min(g.length, along + speed * tickMs / 1000);
      let i = 0;
      while (i < g.cum.length - 2 && g.cum[i + 1] < along) i++;
      const seg = g.cum[i + 1] - g.cum[i] || 1;
      const f = (along - g.cum[i]) / seg;
      const a = g.points[i], b = g.points[i + 1];
      const pos: LatLon = [a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])];
      this.onFix(pos, 5, null, speed, null, Date.now());
    }, tickMs);
  }

  /** For demos and tests: pretend the next fix is somewhere else (e.g. a wrong turn). */
  injectFix(pos: LatLon) {
    this.onFix(pos, 5, null, 1.5, null, Date.now());
  }

  private onFix(pos: LatLon, acc: number | null, heading: number | null, speed: number | null, alt: number | null, t: number) {
    const s = this.state;
    if (s.status !== 'navigating' && s.status !== 'rerouting') return;
    const g = s.geometry;
    if (!g) return;
    const now = t || Date.now();
    const dt = this.lastFixAt ? Math.min(30, (now - this.lastFixAt) / 1000) : 0;
    this.lastFixAt = now;

    const track = (acc == null || acc < 60) ? [...s.track, { lat: pos[0], lon: pos[1], t: now / 1000, alt, acc }] : s.track;
    const p = project(g, pos, s.geometry ? Math.max(0, this.hintSegment()) : 0);
    const air = airAhead(g, p.along);
    const doseSoFar = s.doseSoFar + (air.now ?? 0) * RMV[s.mode] * dt / 3600;

    // Heading: GPS course when moving, otherwise the route's direction.
    let hdg = heading != null && Number.isFinite(heading) && (speed ?? 0) > 1 ? heading : null;
    if (hdg == null && p.segment < g.points.length - 1) {
      const a = g.points[p.segment], b = g.points[p.segment + 1];
      hdg = (Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI + 360) % 360;
    }

    const next = s.turns.find(m => m.at > p.along + 3) ?? null;
    const remainingM = Math.max(0, g.length - p.along);
    const fullTime = s.candidate?.travel_time_s ?? 0;
    const remainingS = g.length > 0 ? fullTime * remainingM / g.length : 0;

    this.set({
      position: pos, accuracy: acc, heading: hdg, speed, along: Math.max(p.along, s.along - 20), offRoute: p.offRoute,
      nextTurn: next, distanceToTurn: next ? next.at - p.along : 0, remainingM, remainingS,
      pm25Now: air.now, pm25PeakAhead: air.peak, peakIn: air.peakIn, doseSoFar, track, error: null,
    });

    // Arrived?
    if (s.destination && haversine(pos, [s.destination.lat, s.destination.lon]) < ARRIVE_M + (acc ?? 0) / 2) {
      this.finish();
      return;
    }
    if (remainingM < 15) { this.finish(); return; }

    // Off route?
    const threshold = Math.max(OFF_ROUTE_M, (acc ?? 0) * 1.2);
    if (p.offRoute > threshold) {
      this.offCount += 1;
      if (this.offCount >= 2 && Date.now() - this.lastRerouteAt > 8000) void this.reroute(pos);
    } else {
      this.offCount = 0;
    }
  }

  private hintSegment(): number {
    const g = this.state.geometry;
    if (!g) return 0;
    let i = 0;
    while (i < g.cum.length - 2 && g.cum[i + 1] < this.state.along) i++;
    return i;
  }

  private async reroute(from: LatLon) {
    if (this.busy || !this.state.destination) return;
    this.busy = true;
    this.lastRerouteAt = Date.now();
    this.set({ status: 'rerouting' });
    try {
      const d = this.state.destination;
      const resp = await postRoute({ origin: from, destination: [d.lat, d.lon], mode: this.state.mode });
      const c = pick(resp, this.state.preference);
      if (!c) throw new Error('no route');
      this.adopt(c, resp.data.fetched_at);
      this.set({ reroutes: this.state.reroutes + 1, status: 'navigating' });
      this.notify('Off route. New route from where you are.', 'warn');
    } catch (e) {
      this.set({ status: 'navigating' });
      this.notify(e instanceof Error ? `Could not reroute: ${e.message}` : 'Could not reroute.', 'warn');
    } finally {
      this.offCount = 0;
      this.busy = false;
    }
  }

  private adopt(c: RouteCandidate, dataStamp: string | null) {
    const geometry = buildGeometry(c.route, c.edge_toxicities);
    this.set({ candidate: c, geometry, turns: maneuvers(geometry), along: 0, offRoute: 0, dataStamp,
      remainingM: geometry.length, remainingS: c.travel_time_s, lastCheckAt: Date.now() });
  }

  /** Ask for routes from here; switch if one saves at least 10% of the remaining dose. */
  async checkForCleaner(reason: 'timer' | 'data' | 'manual') {
    const s = this.state;
    if (this.busy || s.status !== 'navigating' || !s.position || !s.destination || !s.candidate || !s.geometry) return;
    if (s.remainingM < 400) return;
    this.busy = true;
    try {
      const resp = await postRoute({ origin: s.position, destination: [s.destination.lat, s.destination.lon], mode: s.mode });
      const best = resp.candidates.reduce((a, b) => (b.dose_ug < a.dose_ug ? b : a), resp.candidates[0]);
      const left = remainingDose(s.candidate, s.geometry, s.along);
      const dataChanged = resp.data.fetched_at !== s.dataStamp;
      this.set({ lastCheckAt: Date.now() });
      if (best && left > 0 && best.dose_ug < left * (1 - CLEANER_GAIN) && s.preference !== 'Fastest') {
        const gain = Math.round((1 - best.dose_ug / left) * 100);
        this.adopt(best, resp.data.fetched_at);
        this.set({ cleanerSwitches: this.state.cleanerSwitches + 1 });
        this.notify(`${dataChanged ? 'Air data updated. ' : ''}Cleaner route found: ${gain}% less PM2.5 for the rest of the trip.`, 'good');
      } else if (reason === 'manual') {
        this.notify('You are already on the cleanest option.', 'info');
      } else if (dataChanged) {
        this.set({ dataStamp: resp.data.fetched_at });
      }
    } catch {
      if (reason === 'manual') this.notify('Could not reach the server to check for a cleaner route.', 'warn');
    } finally {
      this.busy = false;
    }
  }

  private finish() {
    this.clearWatchers();
    this.set({ status: 'arrived', endedAt: Date.now(), remainingM: 0, remainingS: 0, nextTurn: null });
  }

  /** End guidance. keepSummary=false also forgets the trip. */
  stop(keepSummary = true) {
    this.clearWatchers();
    if (keepSummary && this.state.status !== 'idle') this.set({ status: 'arrived', endedAt: this.state.endedAt ?? Date.now() });
    else { this.state = empty(); this.listeners.forEach(l => l()); }
    this.offCount = 0;
    this.lastFixAt = 0;
  }

  private clearWatchers() {
    if (this.watchId) { void Geolocation.clearWatch({ id: this.watchId }); this.watchId = null; }
    if (this.webWatch != null) { navigator.geolocation?.clearWatch(this.webWatch); this.webWatch = null; }
    if (this.simTimer != null) { window.clearInterval(this.simTimer); this.simTimer = null; }
    if (this.checkTimer != null) { window.clearInterval(this.checkTimer); this.checkTimer = null; }
  }
}

export const navigationSession = new NavigationSession();

// Handy for demos and automated checks in development builds.
if (import.meta.env.DEV) (window as unknown as { __fudgeNav: NavigationSession }).__fudgeNav = navigationSession;
