import { useEffect } from 'react';
import maplibregl from 'maplibre-gl';
import { useJourneyContext } from '../context/JourneyContext';
import { toMapCoord } from '../lib/geo';

interface AgentSimProps { map: maplibregl.Map | null; }

const SOURCE_ID = 'journey-agent-source';
const LAYER_ID = 'journey-agent-layer';

/** A view of the JourneyRuntime agent; it owns no timers, requests, or route state. */
export function AgentSim({ map }: AgentSimProps) {
  const { liveAir, routing } = useJourneyContext();
  const agent = liveAir.agent;

  useEffect(() => {
    if (!map || !map.isStyleLoaded() || !agent) return;
    const data = {
      type: 'FeatureCollection' as const,
      features: [{
        type: 'Feature' as const,
        properties: {},
        geometry: { type: 'Point' as const, coordinates: toMapCoord(agent.position) },
      }],
    };
    const source = map.getSource(SOURCE_ID) as maplibregl.GeoJSONSource | undefined;
    if (source) {
      source.setData(data);
      return;
    }
    map.addSource(SOURCE_ID, { type: 'geojson', data });
    map.addLayer({
      id: LAYER_ID,
      type: 'circle',
      source: SOURCE_ID,
      paint: {
        'circle-radius': 8,
        'circle-color': '#FFFFFF',
        'circle-stroke-width': 3,
        'circle-stroke-color': '#C96442',
      },
    });
  }, [map, agent]);

  if (!agent) return null;
  const statusText = agent.status === 'warning' ? 'Exposure zone ahead'
    : agent.status === 'finished' ? 'Destination reached' : 'Proceeding';

  return (
    <div className="card" style={{ padding: 'var(--sp-4)', display: 'flex', flexDirection: 'column', gap: 'var(--sp-4)' }}>
      <div style={{ fontSize: 'var(--text-xs)', textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--text-muted)' }}>Simulated trip along your route</div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--sp-4)' }}>
        <div><div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>Mode</div><div style={{ fontSize: 'var(--text-sm)' }}>{routing.mode.replace('_', ' ')}</div></div>
        <div><div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>Progress</div><div style={{ fontSize: 'var(--text-sm)', fontVariantNumeric: 'tabular-nums' }}>{agent.progress.toFixed(0)}%</div></div>
      </div>
      <div><div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>Status</div><div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, color: agent.status === 'warning' ? 'var(--high-risk)' : 'var(--text-primary)' }}>{statusText}</div></div>
      <div><div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>Wake</div><div style={{ fontSize: 'var(--text-sm)', color: agent.wakeDetected ? 'var(--high-risk)' : 'var(--route-safe)' }}>{agent.wakeDetected ? 'Detected' : 'Clear'}</div></div>
    </div>
  );
}
