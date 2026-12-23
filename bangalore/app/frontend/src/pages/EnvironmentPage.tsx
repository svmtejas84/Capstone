import { useEffect, useState } from 'react';
import maplibregl from 'maplibre-gl';
import { usePlumeStream } from '../hooks/usePlumeStream';
import { LiveAirMap } from '../components/environment/LiveAirMap';
import { AirPulse } from '../components/environment/AirPulse';
import { PollutionLegend } from '../components/environment/PollutionLegend';
import { WakeAlert } from '../components/environment/WakeAlert';
import { AgentSim } from '../components/AgentSim';
import { useJourneyContext } from '../context/JourneyContext';
import { MapErrorBoundary } from '../components/common/MapErrorBoundary';
import { DataProvenance } from '../components/data/DataFreshness';
import { useDataStatus } from '../hooks/useDataStatus';

export function EnvironmentPage() {
  const { data: plume, error } = usePlumeStream();
  const [mapInstance, setMapInstance] = useState<maplibregl.Map | null>(null);
  const { routing, equilibrium, startLiveAir } = useJourneyContext();
  const { status } = useDataStatus();
  const currentData = equilibrium.result || routing.data;

  useEffect(() => { startLiveAir(); }, [startLiveAir]);

  return (
    <div style={{ display: 'flex', flex: 1, width: '100%', minHeight: 0, position: 'relative', overflow: 'hidden' }}>
      <div style={{ flex: 1, position: 'relative', zIndex: 1 }}>
        <MapErrorBoundary>
          <LiveAirMap
            plume={plume}
            candidates={currentData?.candidates || []}
            selectedCandidateId={routing.selectedCandidateId || currentData?.stable_corridor_id || null}
            onMapLoaded={setMapInstance}
          />
        </MapErrorBoundary>
      </div>

      <div className="side-panel">
        <AirPulse plume={plume} />
        <div className="card" style={{ padding: 16 }}>
          <div className="uppercase-label" style={{ marginBottom: 8 }}>Where this data comes from</div>
          <DataProvenance status={status ?? plume?.data ?? null} />
        </div>
        {plume && <WakeAlert plume={plume} />}
        {currentData && <AgentSim map={mapInstance} />}
        <PollutionLegend />
        {error && !plume && (
          <div className="card" style={{ padding: 14, color: 'var(--high-risk)', fontSize: 'var(--text-sm)' }}>{error}</div>
        )}
      </div>
    </div>
  );
}
