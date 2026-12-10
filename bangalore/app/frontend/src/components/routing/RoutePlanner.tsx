import { ArrowUpDown } from 'lucide-react';
import { LocationInput } from './LocationInput';
import { ModeSelector } from './ModeSelector';
import { RouteRequest } from '../../api/client';
import { useJourneyContext } from '../../context/JourneyContext';

interface RoutePlannerProps {
  onPlanRoute: (request: RouteRequest) => void;
  onLocationSelect?: (lat: number, lon: number) => void;
  isLoading: boolean;
  error: string | null;
}

export function RoutePlanner({ onPlanRoute, onLocationSelect, isLoading, error }: RoutePlannerProps) {
  const { routing, setOrigin, setDestination, setMode } = useJourneyContext();
  const { origin, destination, mode } = routing;
  const isReady = origin !== null && destination !== null;

  const plan = () => {
    if (!origin || !destination) return;
    onPlanRoute({ origin: [origin.lat, origin.lon], destination: [destination.lat, destination.lon], mode });
  };

  return (
    <div className="card" style={{ padding: 16, display: 'flex', flexDirection: 'column', gap: 14 }}>
      <ModeSelector value={mode} onChange={setMode} />
      <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 8, position: 'relative' }}>
          <LocationInput label="Starting point" marker="origin" value={origin} placeholder="Choose starting point"
            onChange={v => { setOrigin(v); if (v) onLocationSelect?.(v.lat, v.lon); }} />
          <span aria-hidden style={{ position: 'absolute', left: 6, top: 30, height: 18, borderLeft: '2px dotted var(--text-muted)' }} />
          <LocationInput label="Destination" marker="destination" value={destination} placeholder="Choose destination"
            onChange={v => { setDestination(v); if (v) onLocationSelect?.(v.lat, v.lon); }} />
        </div>
        <button onClick={() => { const t = origin; setOrigin(destination); setDestination(t); }} aria-label="Swap start and destination"
          style={{ width: 34, height: 34, borderRadius: 999, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-secondary)' }}>
          <ArrowUpDown size={17} />
        </button>
      </div>

      {error && (
        <div style={{ padding: '8px 12px', background: 'var(--high-risk-dim)', borderRadius: 10, color: 'var(--high-risk)', fontSize: 'var(--text-sm)' }}>{error}</div>
      )}

      <button className="btn-primary" onClick={plan} disabled={!isReady || isLoading}>
        {isLoading ? 'Planning…' : 'Find cleaner routes'}
      </button>
      {!isReady && (
        <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', textAlign: 'center', marginTop: -6 }}>
          Search a place, or click anywhere on the map to drop a pin.
        </div>
      )}
    </div>
  );
}
