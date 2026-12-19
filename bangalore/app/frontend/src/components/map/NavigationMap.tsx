import { useEffect, useRef, useState } from 'react';
import maplibregl from 'maplibre-gl';
import { Layers } from 'lucide-react';
import { toMapCoord, boundsFromRoute } from '../../lib/geo';
import { RouteLayer } from './RouteLayer';
import { RoadAirLayer } from './RoadAirLayer';
import { MapControls } from './MapControls';
import { MapLegend } from './MapLegend';
import { RouteCandidate } from '../../api/client';
import { usePaperMap } from '../../hooks/usePaperMap';
import { nameForPoint } from '../../api/geocoder';
import { journeyRuntime } from '../../runtime/JourneyRuntime';
import { useDataStatus } from '../../hooks/useDataStatus';

interface NavigationMapProps {
  origin: [number, number] | null;
  destination: [number, number] | null;
  candidates: RouteCandidate[];
  selectedCandidateId: string | null;
  onCandidateSelect?: (id: string) => void;
  onMapLoaded?: (map: maplibregl.Map) => void;
  isLoading: boolean;
  leftPadding?: number;
}

function markerEl(kind: 'origin' | 'destination'): HTMLElement {
  const el = document.createElement('div');
  if (kind === 'origin') {
    el.style.cssText = 'width:18px;height:18px;border-radius:50%;background:#FFFFFF;border:5px solid #1E2A30;box-shadow:0 1px 4px rgba(0,0,0,.35)';
  } else {
    el.innerHTML = `<svg width="30" height="40" viewBox="0 0 30 40"><path d="M15 39s13-13.6 13-23A13 13 0 0 0 2 16c0 9.4 13 23 13 23z" fill="#C5432E" stroke="#8E2A1D" stroke-width="1.5"/><circle cx="15" cy="16" r="5" fill="#7A2418"/></svg>`;
    el.style.cssText = 'width:30px;height:40px;filter:drop-shadow(0 2px 2px rgba(0,0,0,.3))';
  }
  return el;
}

export function NavigationMap({
  origin, destination, candidates, selectedCandidateId, onCandidateSelect, onMapLoaded, isLoading, leftPadding,
}: NavigationMapProps) {
  const { containerRef, mapRef, ready, online } = usePaperMap(onMapLoaded);
  const originMarkerRef = useRef<maplibregl.Marker | null>(null);
  const destinationMarkerRef = useRef<maplibregl.Marker | null>(null);
  const [showAir, setShowAir] = useState(true);
  const { status } = useDataStatus();

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready) return;
    originMarkerRef.current?.remove();
    originMarkerRef.current = origin ? new maplibregl.Marker({ element: markerEl('origin') }).setLngLat(toMapCoord(origin)).addTo(map) : null;
    destinationMarkerRef.current?.remove();
    destinationMarkerRef.current = destination
      ? new maplibregl.Marker({ element: markerEl('destination'), anchor: 'bottom' }).setLngLat(toMapCoord(destination)).addTo(map)
      : null;
  }, [origin, destination, ready, mapRef]);

  // Right-click / long-press style: click on empty map offers "directions from/to here".
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready) return;
    const popup = new maplibregl.Popup({ closeButton: true, maxWidth: '240px' });
    const onClick = (e: maplibregl.MapMouseEvent) => {
      const hit = map.queryRenderedFeatures(e.point, { layers: ['route-layer-hit', 'stations-circle'].filter(id => map.getLayer(id)) });
      if (hit.length) return;
      const { lat, lng } = e.lngLat;
      const node = document.createElement('div');
      node.style.cssText = 'display:flex;flex-direction:column;gap:6px';
      node.innerHTML = `<div style="font-size:12px;color:#4D5A5E">${lat.toFixed(5)}, ${lng.toFixed(5)}</div>`;
      const mk = (label: string, fn: () => void) => {
        const b = document.createElement('button');
        b.textContent = label;
        b.style.cssText = 'text-align:left;padding:6px 10px;border-radius:8px;border:1px solid #D8D0BB;background:#FBF9F3;font-weight:600;cursor:pointer;font-family:inherit';
        b.onclick = () => { fn(); popup.remove(); };
        node.appendChild(b);
      };
      const place = { display_name: `Dropped pin (${lat.toFixed(4)}, ${lng.toFixed(4)})`, lat, lon: lng };
      const head = node.firstChild as HTMLDivElement;
      // Name the pin with Google Maps (reverse geocoding) when the server has a key.
      void nameForPoint(lat, lng, place.display_name).then(name => {
        if (name === place.display_name) return;
        place.display_name = name;
        head.innerHTML = `<div style="font-weight:600;color:#1E2A30">${name.replace(/</g, '&lt;')}</div><div style="font-size:12px;color:#4D5A5E">${lat.toFixed(5)}, ${lng.toFixed(5)}</div>`;
      });
      mk('Directions from here', () => journeyRuntime.setOrigin({ ...place }));
      mk('Directions to here', () => journeyRuntime.setDestination({ ...place }));
      popup.setLngLat(e.lngLat).setDOMContent(node).addTo(map);
    };
    map.on('click', onClick);
    return () => { map.off('click', onClick); popup.remove(); };
  }, [ready, mapRef]);

  const lastFitKeyRef = useRef<string | null>(null);
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    const pad = { top: 80, bottom: 80, left: leftPadding ?? Math.min(window.innerWidth * 0.36, 470), right: 80 };
    const mobile = window.innerWidth <= 768;
    const padding = mobile ? { top: 50, bottom: Math.min(window.innerHeight * 0.5, 400), left: 40, right: 40 } : pad;
    if (candidates.length) {
      const id = selectedCandidateId || candidates[0].id;
      const key = `${id}:${candidates[0].route[0]?.join(',')}`;
      if (lastFitKeyRef.current === key) return;
      lastFitKeyRef.current = key;
      const candidate = candidates.find(c => c.id === id) || candidates[0];
      const bounds = boundsFromRoute(candidates.flatMap(c => c.route).length ? candidates.flatMap(c => c.route) : candidate.route);
      if (bounds) map.fitBounds(bounds, { padding, duration: 700 });
    } else if (origin && destination) {
      const key = `${origin.join(',')}-${destination.join(',')}`;
      if (lastFitKeyRef.current === key) return;
      lastFitKeyRef.current = key;
      const bounds = boundsFromRoute([origin, destination]);
      if (bounds) map.fitBounds(bounds, { padding, duration: 700 });
    }
  }, [ready, candidates, selectedCandidateId, origin, destination, mapRef, leftPadding]);

  const map = mapRef.current;
  return (
    <div style={{ position: 'relative', width: '100%', height: '100%' }}>
      <div ref={containerRef} style={{ width: '100%', height: '100%' }} />

      {isLoading && (
        <div className="card" style={{
          position: 'absolute', top: 20, left: '50%', transform: 'translateX(-50%)', padding: '8px 16px',
          color: 'var(--text-primary)', fontSize: 'var(--text-sm)', display: 'flex', alignItems: 'center', gap: 10, borderRadius: 999,
        }}>
          <div style={{ width: 14, height: 14, border: '2px solid var(--accent)', borderTopColor: 'transparent', borderRadius: '50%', animation: 'spin 1s linear infinite' }} />
          Finding the cleanest corridor…
        </div>
      )}

      {map && ready && (
        <>
          <RoadAirLayer map={map} online={online} showAir={showAir} airOpacity={candidates.length ? 0.45 : 0.8} dataKey={status?.fetched_at ?? status?.mode} detailStreets />
          <RouteLayer map={map} candidates={candidates} selectedCandidateId={selectedCandidateId} onSelect={onCandidateSelect ?? (() => {})} />
          <MapControls map={map} />
          <button className="card" onClick={() => setShowAir(v => !v)} title="Toggle PM2.5 on roads"
            style={{ position: 'absolute', right: 16, top: 16, padding: '8px 12px', display: 'flex', alignItems: 'center', gap: 8, fontSize: 'var(--text-sm)', fontWeight: 600, borderRadius: 999, color: showAir ? 'var(--accent)' : 'var(--text-secondary)' }}>
            <Layers size={16} /> Air on roads {showAir ? 'on' : 'off'}
          </button>
          <MapLegend />
        </>
      )}
    </div>
  );
}
