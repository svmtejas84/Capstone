import { useEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react';
import { useNavigate } from 'react-router-dom';
import maplibregl from 'maplibre-gl';
import {
  ArrowUp, ArrowUpLeft, ArrowUpRight, CornerUpLeft, CornerUpRight, Flag, Heart, Leaf, LocateFixed, Navigation, Play,
  RefreshCw, RotateCcw, Scale, Square, Wind, X, Zap,
} from 'lucide-react';
import { KeepAwake } from '@capacitor-community/keep-awake';
import { Haptics, ImpactStyle } from '@capacitor/haptics';
import { usePaperMap } from '../hooks/usePaperMap';
import { useJourneyContext } from '../context/JourneyContext';
import { useDataStatus } from '../hooks/useDataStatus';
import { navigationSession, NavState } from '../runtime/NavigationSession';
import { formatDistance, maneuverText, Maneuver, LatLon } from '../lib/navigation';
import { pm25Band, pm25Color } from '../lib/airQuality';
import { firstLabelLayer } from '../lib/mapStyle';
import { LocationInput } from '../components/routing/LocationInput';
import { ModeSelector, MODE_LABEL } from '../components/routing/ModeSelector';
import { TripSummary } from '../components/navigation/TripSummary';
import { latestHeartRate, healthStatus } from '../lib/health';
import { MapErrorBoundary } from '../components/common/MapErrorBoundary';
import { RoadAirLayer } from '../components/map/RoadAirLayer';
import { TransportMode } from '../api/client';

const PREFS = [
  { label: 'Cleanest air', icon: <Leaf size={14} /> },
  { label: 'Balanced', icon: <Scale size={14} /> },
  { label: 'Fastest', icon: <Zap size={14} /> },
];

// A start point for "Simulate drive" when no origin was chosen: Cubbon Park.
const DEMO_START: LatLon = [12.9763, 77.5929];

function useNav(): NavState {
  return useSyncExternalStore(navigationSession.subscribe, navigationSession.getSnapshot);
}

function TurnIcon({ m, size = 34 }: { m: Maneuver | null; size?: number }) {
  const p = { size, strokeWidth: 2.4 };
  switch (m?.type) {
    case 'left': case 'sharp-left': return <CornerUpLeft {...p} />;
    case 'right': case 'sharp-right': return <CornerUpRight {...p} />;
    case 'slight-left': return <ArrowUpLeft {...p} />;
    case 'slight-right': return <ArrowUpRight {...p} />;
    case 'u-turn': return <RotateCcw {...p} />;
    case 'arrive': return <Flag {...p} />;
    default: return <ArrowUp {...p} />;
  }
}

function fmtMin(s: number) {
  const m = Math.round(s / 60);
  return m >= 60 ? `${Math.floor(m / 60)} h ${m % 60} min` : `${Math.max(1, m)} min`;
}

function eta(s: number) {
  return new Date(Date.now() + s * 1000).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit', timeZone: 'Asia/Kolkata' });
}

export function GoPage() {
  const nav = useNav();
  const { routing } = useJourneyContext();
  const active = nav.status === 'navigating' || nav.status === 'rerouting';
  return (
    <div style={{ position: 'relative', flex: 1, minHeight: 0, overflow: 'hidden' }}>
      <MapErrorBoundary>
        <GoMap nav={nav} />
      </MapErrorBoundary>
      {nav.status === 'idle' && <SetupPanel planned={routing} />}
      {nav.status === 'error' && <ErrorPanel message={nav.error} />}
      {active && <Guidance nav={nav} />}
      {nav.status === 'arrived' && <TripSummary nav={nav} onDone={() => navigationSession.stop(false)} />}
    </div>
  );
}

/* ── Map with route, travelled part and the user puck ── */

function GoMap({ nav }: { nav: NavState }) {
  const [follow, setFollow] = useState(true);
  const puck = useRef<maplibregl.Marker | null>(null);
  const { containerRef, mapRef, ready, online } = usePaperMap();
  const active = nav.status === 'navigating' || nav.status === 'rerouting';

  // Route layers
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready) return;
    const before = firstLabelLayer(map);
    const empty: GeoJSON.FeatureCollection = { type: 'FeatureCollection', features: [] };
    if (!map.getSource('go-route')) {
      map.addSource('go-route', { type: 'geojson', data: empty });
      map.addSource('go-done', { type: 'geojson', data: empty });
      map.addSource('go-turn', { type: 'geojson', data: empty });
      const layout = { 'line-join': 'round', 'line-cap': 'round' } as const;
      map.addLayer({ id: 'go-casing', type: 'line', source: 'go-route', layout, paint: { 'line-color': '#FFFFFF', 'line-width': ['interpolate', ['linear'], ['zoom'], 11, 8, 18, 22] } }, before);
      map.addLayer({ id: 'go-line', type: 'line', source: 'go-route', layout, paint: { 'line-color': ['get', 'color'], 'line-width': ['interpolate', ['linear'], ['zoom'], 11, 5, 18, 15] } }, before);
      map.addLayer({ id: 'go-done', type: 'line', source: 'go-done', layout, paint: { 'line-color': '#9AA3A6', 'line-width': ['interpolate', ['linear'], ['zoom'], 11, 5, 18, 15] } }, before);
      map.addLayer({ id: 'go-turn', type: 'circle', source: 'go-turn', paint: { 'circle-radius': 7, 'circle-color': '#FBF9F3', 'circle-stroke-color': '#1E2A30', 'circle-stroke-width': 3 } });
      map.on('dragstart', () => setFollow(false));
    }
  }, [ready, mapRef]);

  // Route geometry, coloured by PM2.5
  useEffect(() => {
    const map = mapRef.current;
    const src = map?.getSource('go-route') as maplibregl.GeoJSONSource | undefined;
    if (!map || !src) return;
    const g = nav.geometry;
    if (!g) { src.setData({ type: 'FeatureCollection', features: [] }); return; }
    src.setData({
      type: 'FeatureCollection',
      features: g.points.slice(0, -1).map((p, i) => ({
        type: 'Feature', properties: { color: pm25Color(g.segConc[i] ?? 0) },
        geometry: { type: 'LineString', coordinates: [[p[1], p[0]], [g.points[i + 1][1], g.points[i + 1][0]]] },
      })),
    });
    if (!active) {
      const lats = g.points.map(p => p[0]), lons = g.points.map(p => p[1]);
      map.fitBounds([[Math.min(...lons), Math.min(...lats)], [Math.max(...lons), Math.max(...lats)]], { padding: 60, duration: 600 });
    }
  }, [nav.geometry, ready, mapRef, active]);

  // Travelled part, next turn, puck, camera
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready) return;
    const g = nav.geometry;
    const done = map.getSource('go-done') as maplibregl.GeoJSONSource | undefined;
    if (done && g && nav.position) {
      const coords: [number, number][] = [];
      for (let i = 0; i < g.points.length && g.cum[i] <= nav.along; i++) coords.push([g.points[i][1], g.points[i][0]]);
      if (coords.length) coords.push([nav.position[1], nav.position[0]]);
      done.setData({ type: 'FeatureCollection', features: coords.length > 1 ? [{ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: coords } }] : [] });
    }
    const turn = map.getSource('go-turn') as maplibregl.GeoJSONSource | undefined;
    turn?.setData({ type: 'FeatureCollection', features: nav.nextTurn && nav.nextTurn.type !== 'arrive'
      ? [{ type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: [nav.nextTurn.point[1], nav.nextTurn.point[0]] } }] : [] });

    if (nav.position) {
      if (!puck.current) {
        const el = document.createElement('div');
        el.className = 'nav-puck';
        el.innerHTML = '<div class="nav-puck-cone"></div><div class="nav-puck-dot"></div>';
        puck.current = new maplibregl.Marker({ element: el, rotationAlignment: 'map', pitchAlignment: 'map' }).setLngLat([nav.position[1], nav.position[0]]).addTo(map);
      }
      puck.current.setLngLat([nav.position[1], nav.position[0]]);
      puck.current.setRotation(nav.heading ?? 0);
      if (active && follow) {
        const zoom = nav.mode === 'car' || nav.mode === 'two_wheeler' ? 16.2 : 17.2;
        map.easeTo({ center: [nav.position[1], nav.position[0]], bearing: nav.heading ?? map.getBearing(), pitch: 50, zoom, duration: 900, padding: { top: 140, bottom: 220, left: 0, right: 0 } });
      }
    } else if (puck.current) {
      puck.current.remove();
      puck.current = null;
    }
  }, [nav.position, nav.along, nav.heading, nav.nextTurn, nav.geometry, active, follow, ready, mapRef, nav.mode]);

  useEffect(() => { if (active) setFollow(true); }, [active]);
  useEffect(() => {
    const map = mapRef.current;
    if (map && ready && !active) map.easeTo({ pitch: 0, bearing: 0, duration: 400 });
  }, [active, ready, mapRef]);

  return (
    <>
      <div ref={containerRef} style={{ position: 'absolute', inset: 0 }} />
      {/* No internet for map tiles (e.g. phone on a LAN-only network): draw the streets from the backend. */}
      {ready && mapRef.current && !online && <RoadAirLayer map={mapRef.current} online={false} showAir={false} dataKey="go" detailStreets />}
      {active && !follow && (
        <button className="btn-primary" onClick={() => setFollow(true)} style={{ position: 'absolute', right: 14, bottom: 'calc(230px + env(safe-area-inset-bottom))', zIndex: 20, borderRadius: 999, padding: '10px 14px', display: 'flex', gap: 6, alignItems: 'center' }}>
          <LocateFixed size={16} /> Re-centre
        </button>
      )}
    </>
  );
}

/* ── Before starting ── */

function SetupPanel({ planned }: { planned: ReturnType<typeof useJourneyContext>['routing'] }) {
  const navigate = useNavigate();
  const [dest, setDest] = useState(planned.destination);
  const [mode, setMode] = useState<TransportMode>(planned.mode);
  const [pref, setPref] = useState('Cleanest air');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const plannedCandidate = useMemo(() => {
    const d = planned.data;
    if (!d) return null;
    return d.candidates.find(c => c.id === planned.selectedCandidateId) ?? d.candidates.find(c => c.recommended) ?? d.candidates[0] ?? null;
  }, [planned]);

  const run = async (fn: () => Promise<void>) => {
    setBusy(true); setError(null);
    try { await fn(); } catch (e) { setError(e instanceof Error ? e.message : 'Could not start navigation.'); } finally { setBusy(false); }
  };
  const destination = dest ? { lat: dest.lat, lon: dest.lon, name: dest.display_name } : null;

  return (
    <div className="side-panel go-setup">
      <div className="card" style={{ padding: 16, display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <Navigation size={18} color="var(--accent)" />
          <h2 style={{ fontSize: 'var(--text-xl)' }}>Navigate</h2>
        </div>
        {plannedCandidate && planned.destination && (
          <div style={{ padding: 12, borderRadius: 12, background: 'var(--accent-dim)', display: 'flex', flexDirection: 'column', gap: 8 }}>
            <div style={{ fontSize: 'var(--text-sm)' }}>
              Your planned route: <b>{plannedCandidate.label}</b> to <b>{planned.destination.display_name.split(',')[0]}</b>, {MODE_LABEL[planned.mode].toLowerCase()},
              {' '}{formatDistance(plannedCandidate.distance_m)}, {fmtMin(plannedCandidate.travel_time_s)}.
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <button className="btn-primary" disabled={busy} style={{ flex: 1 }} onClick={() => run(async () => {
                const d = planned.destination!;
                await navigationSession.startFromHere({ destination: { lat: d.lat, lon: d.lon, name: d.display_name }, mode: planned.mode, preference: plannedCandidate.label });
              })}><Play size={15} /> Start from my location</button>
              <button className="btn-ghost" disabled={busy} onClick={() => run(async () => {
                await navigationSession.start({ candidate: plannedCandidate, mode: planned.mode, simulate: true, dataStamp: planned.data?.data.fetched_at,
                  destination: { lat: planned.destination!.lat, lon: planned.destination!.lon, name: planned.destination!.display_name } });
              })}>Simulate</button>
            </div>
          </div>
        )}
        <ModeSelector value={mode} onChange={setMode} />
        <LocationInput label="Destination" marker="destination" value={dest} onChange={setDest} placeholder="Where to?" />
        <div role="radiogroup" aria-label="Route preference" style={{ display: 'flex', gap: 6 }}>
          {PREFS.map(p => (
            <button key={p.label} role="radio" aria-checked={pref === p.label} onClick={() => setPref(p.label)} className="pill"
              style={{ display: 'inline-flex', gap: 5, alignItems: 'center', padding: '6px 10px', cursor: 'pointer',
                background: pref === p.label ? 'var(--accent)' : 'var(--surface-raised)', color: pref === p.label ? 'var(--text-on-accent)' : 'var(--text-secondary)',
                borderColor: pref === p.label ? 'var(--accent)' : 'var(--border-default)' }}>
              {p.icon}{p.label}
            </button>
          ))}
        </div>
        {error && <div style={{ padding: '8px 12px', background: 'var(--high-risk-dim)', borderRadius: 10, color: 'var(--high-risk)', fontSize: 'var(--text-sm)' }}>{error}</div>}
        <button className="btn-primary" disabled={!destination || busy} onClick={() => run(() => navigationSession.startFromHere({ destination: destination!, mode, preference: pref }))}>
          {busy ? 'Finding your route…' : 'Start from my location'}
        </button>
        <button className="btn-ghost" disabled={!destination || busy} onClick={() => run(() => navigationSession.startFromHere({ destination: destination!, mode, preference: pref, simulateFrom: DEMO_START }))}>
          Simulate a trip from Cubbon Park
        </button>
        <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', lineHeight: 1.5 }}>
          Guidance follows your GPS. If you leave the route it plans again from where you are, and every two minutes (or when the air data refreshes)
          it switches to a route that would cut the rest of your PM2.5 dose by 10% or more.
        </p>
        <button className="btn-ghost" onClick={() => navigate('/navigate')} style={{ fontSize: 'var(--text-sm)' }}>Compare routes first</button>
      </div>
    </div>
  );
}

function ErrorPanel({ message }: { message: string | null }) {
  return (
    <div className="side-panel go-setup">
      <div className="card" style={{ padding: 16, display: 'flex', flexDirection: 'column', gap: 10 }}>
        <b>Navigation could not start</b>
        <span style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>{message}</span>
        <button className="btn-primary" onClick={() => navigationSession.stop(false)}>Back</button>
      </div>
    </div>
  );
}

/* ── While moving ── */

function Guidance({ nav }: { nav: NavState }) {
  const data = useDataStatus();
  const [hr, setHr] = useState<number | null>(null);
  const lastBuzz = useRef<number | null>(null);

  // Keep the screen on while guiding.
  useEffect(() => {
    KeepAwake.keepAwake().catch(() => {});
    return () => { KeepAwake.allowSleep().catch(() => {}); };
  }, []);

  // Buzz once as a turn gets close.
  useEffect(() => {
    const t = nav.nextTurn;
    if (!t || t.type === 'arrive') return;
    const near = nav.mode === 'car' || nav.mode === 'two_wheeler' ? 120 : 40;
    if (nav.distanceToTurn < near && lastBuzz.current !== t.at) {
      lastBuzz.current = t.at;
      Haptics.impact({ style: ImpactStyle.Medium }).catch(() => navigator.vibrate?.(120));
    }
  }, [nav.nextTurn, nav.distanceToTurn, nav.mode]);

  // A fresh air-data fetch is a reason to look for a cleaner route.
  const fetchedAt = data.status?.fetched_at ?? null;
  useEffect(() => {
    if (fetchedAt && nav.dataStamp && fetchedAt !== nav.dataStamp) void navigationSession.checkForCleaner('data');
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchedAt]);

  // Heart rate from Samsung Health / Galaxy Watch, if allowed.
  useEffect(() => {
    let stop = false;
    const tick = async () => {
      const st = await healthStatus();
      if (!st.allGranted || stop || !nav.startedAt) return;
      const bpm = await latestHeartRate(nav.startedAt);
      if (!stop) setHr(bpm);
    };
    void tick();
    const id = window.setInterval(tick, 60_000);
    return () => { stop = true; window.clearInterval(id); };
  }, [nav.startedAt]);

  const t = nav.nextTurn;
  const band = nav.pm25Now != null ? pm25Band(nav.pm25Now) : null;
  const notice = nav.notice && Date.now() - nav.notice.at < 9000 ? nav.notice : null;

  return (
    <>
      <div className="nav-banner" role="status" aria-live="polite">
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <TurnIcon m={t} />
          <div style={{ display: 'flex', flexDirection: 'column' }}>
            <span style={{ fontSize: 28, fontWeight: 700, lineHeight: 1.1 }}>{t ? formatDistance(nav.distanceToTurn) : '…'}</span>
            <span style={{ fontSize: 'var(--text-md)', opacity: .9 }}>{nav.status === 'rerouting' ? 'Finding a new route…' : t ? maneuverText(t) : 'Head along the route'}</span>
          </div>
        </div>
        {nav.pm25PeakAhead != null && nav.pm25Now != null && nav.pm25PeakAhead > Math.max(90, nav.pm25Now * 1.25) && nav.peakIn != null && nav.peakIn > 30 && (
          <div style={{ marginTop: 8, fontSize: 'var(--text-sm)', display: 'flex', alignItems: 'center', gap: 6, opacity: .95 }}>
            <Wind size={14} /> Dirtier air ({Math.round(nav.pm25PeakAhead)} µg/m³) in {formatDistance(nav.peakIn)}
          </div>
        )}
      </div>

      {notice && (
        <div className="nav-toast" style={{ background: notice.kind === 'good' ? 'var(--route-safe)' : notice.kind === 'warn' ? 'var(--caution)' : 'var(--text-primary)' }}>
          {notice.text}
        </div>
      )}

      <div className="nav-sheet card">
        <div style={{ display: 'flex', alignItems: 'baseline', gap: 10 }}>
          <span style={{ fontSize: 26, fontWeight: 700, color: 'var(--route-safe)' }}>{fmtMin(nav.remainingS)}</span>
          <span style={{ color: 'var(--text-secondary)' }}>{formatDistance(nav.remainingM)} · arrive {eta(nav.remainingS)}</span>
          {nav.simulated && <span className="pill" style={{ marginLeft: 'auto' }}>Simulated</span>}
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
          <Stat label="PM2.5 here" value={nav.pm25Now != null ? `${Math.round(nav.pm25Now)}` : '–'} unit="µg/m³" color={band?.color} sub={band?.label} />
          <Stat label="Inhaled so far" value={nav.doseSoFar.toFixed(1)} unit="µg" sub={`plan ${nav.plannedDose.toFixed(1)} µg`} />
          {hr != null
            ? <Stat label="Heart rate" value={`${Math.round(hr)}`} unit="bpm" icon={<Heart size={12} color="var(--high-risk)" />} sub="Samsung Health" />
            : <Stat label="Route" value={nav.candidate?.label ?? '–'} sub={`${nav.reroutes} reroutes · ${nav.cleanerSwitches} cleaner`} />}
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <button className="btn-ghost" style={{ flex: 1, display: 'flex', gap: 6, alignItems: 'center', justifyContent: 'center' }} onClick={() => void navigationSession.checkForCleaner('manual')}>
            <RefreshCw size={15} /> Cleaner route?
          </button>
          <button className="btn-primary" style={{ flex: 1, background: 'var(--high-risk)', borderColor: 'var(--high-risk)', display: 'flex', gap: 6, alignItems: 'center', justifyContent: 'center' }} onClick={() => navigationSession.stop(true)}>
            <Square size={14} /> End trip
          </button>
          <button className="btn-ghost" aria-label="Cancel without saving" onClick={() => navigationSession.stop(false)} style={{ padding: '0 12px' }}><X size={16} /></button>
        </div>
      </div>
    </>
  );
}

function Stat({ label, value, unit, sub, color, icon }: { label: string; value: string; unit?: string; sub?: string; color?: string; icon?: React.ReactNode }) {
  return (
    <div style={{ padding: '8px 10px', borderRadius: 12, background: 'var(--surface-deep)', minWidth: 0 }}>
      <div style={{ fontSize: 11, color: 'var(--text-muted)', display: 'flex', gap: 4, alignItems: 'center' }}>{icon}{label}</div>
      <div style={{ fontSize: 'var(--text-lg)', fontWeight: 700, color, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
        {value}{unit && <span style={{ fontSize: 11, fontWeight: 500, color: 'var(--text-muted)' }}> {unit}</span>}
      </div>
      {sub && <div style={{ fontSize: 11, color: 'var(--text-muted)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{sub}</div>}
    </div>
  );
}
