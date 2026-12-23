import { useEffect, useRef, useState } from 'react';
import maplibregl from 'maplibre-gl';
import { boundsFromRoute } from '../../lib/geo';
import { PlumeResponse, RouteCandidate } from '../../api/client';
import { WakeLayer } from '../map/WakeLayer';
import { RouteLayer } from '../map/RouteLayer';
import { RoadAirLayer } from '../map/RoadAirLayer';
import { StationsLayer } from '../map/StationsLayer';
import { MapControls } from '../map/MapControls';
import { MapLegend } from '../map/MapLegend';
import { usePaperMap } from '../../hooks/usePaperMap';

interface LiveAirMapProps {
  plume: PlumeResponse | null;
  candidates: RouteCandidate[];
  selectedCandidateId: string | null;
  onMapLoaded?: (map: maplibregl.Map) => void;
}

function Toggle({ label, checked, onChange }: { label: string; checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 'var(--text-sm)', cursor: 'pointer', color: 'var(--text-primary)' }}>
      <input type="checkbox" checked={checked} onChange={e => onChange(e.target.checked)} style={{ accentColor: 'var(--accent)' }} /> {label}
    </label>
  );
}

export function LiveAirMap({ plume, candidates, selectedCandidateId, onMapLoaded }: LiveAirMapProps) {
  const { containerRef, mapRef, ready, online } = usePaperMap(onMapLoaded);
  const [showAir, setShowAir] = useState(true);
  const [showStations, setShowStations] = useState(true);
  const [showWake, setShowWake] = useState(true);
  const [showRoute, setShowRoute] = useState(true);

  const lastFitKeyRef = useRef<string | null>(null);
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map || !candidates.length) return;
    const key = candidates[0].route[0]?.join(',') ?? '';
    if (lastFitKeyRef.current === key) return;
    lastFitKeyRef.current = key;
    const bounds = boundsFromRoute(candidates.flatMap(c => c.route));
    if (bounds) map.fitBounds(bounds, { padding: { top: 80, bottom: 80, left: Math.min(window.innerWidth * 0.36, 470), right: 80 }, duration: 700 });
  }, [ready, candidates, mapRef]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready) return;
    for (const id of ['route-layer-casing', 'route-layer-color', 'route-alt-casing', 'route-alt-line', 'route-layer-hit']) {
      if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', showRoute ? 'visible' : 'none');
    }
  }, [showRoute, ready, mapRef, candidates]);

  const map = mapRef.current;
  return (
    <div style={{ position: 'relative', width: '100%', height: '100%' }}>
      <div ref={containerRef} style={{ width: '100%', height: '100%' }} />
      {map && ready && (
        <>
          <RoadAirLayer map={map} online={online} showAir={showAir} dataKey={plume?.timestamp ?? plume?.data?.mode} detailStreets />
          {plume && <WakeLayer map={map} plume={plume} visible={showWake} />}
          {candidates.length > 0 && <RouteLayer map={map} candidates={candidates} selectedCandidateId={selectedCandidateId} onSelect={() => {}} />}
          {plume && <StationsLayer map={map} stations={plume.stations} visible={showStations} />}
          <MapControls map={map} />
          <MapLegend />
          <div className="card" style={{ position: 'absolute', right: 16, top: 16, padding: '12px 14px', display: 'flex', flexDirection: 'column', gap: 6, zIndex: 20 }}>
            <div className="uppercase-label">Layers</div>
            <Toggle label="PM2.5 on roads" checked={showAir} onChange={setShowAir} />
            <Toggle label="Monitors & model grid" checked={showStations} onChange={setShowStations} />
            <Toggle label="Downwind zone" checked={showWake} onChange={setShowWake} />
            {candidates.length > 0 && <Toggle label="Your route" checked={showRoute} onChange={setShowRoute} />}
          </div>
        </>
      )}
    </div>
  );
}
