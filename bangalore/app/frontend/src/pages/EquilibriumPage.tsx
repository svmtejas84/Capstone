import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { NavigationMap } from '../components/map/NavigationMap';
import { EquilibriumPanel } from '../components/equilibrium/EquilibriumPanel';
import { useMapState } from '../hooks/useMapState';
import { useJourneyContext } from '../context/JourneyContext';

export function EquilibriumPage() {
  const { routing, equilibrium } = useJourneyContext();
  const [selectedCandidateId, setSelectedCandidateId] = useState<string | null>(null);
  
  const { setMap, fitToRoute } = useMapState();

  useEffect(() => {
    // If the simulation is complete, we prefer showing the equilibrium result's stable_corridor_id
    // Otherwise fallback to routing.data
    const currentData = equilibrium.result || routing.data;
    if (currentData) {
      setSelectedCandidateId(currentData.stable_corridor_id);
      const rec = currentData.candidates.find(c => c.id === currentData.stable_corridor_id) || currentData.candidates[0];
      if (rec) fitToRoute(rec.route);
    }
  }, [routing.data, equilibrium.result, fitToRoute]);

  const handleCandidateSelect = (id: string) => {
    setSelectedCandidateId(id);
    const currentData = equilibrium.result || routing.data;
    if (currentData) {
      const candidate = currentData.candidates.find(c => c.id === id);
      if (candidate) fitToRoute(candidate.route);
    }
  };

  const activeResponse = equilibrium.result || routing.data;

  return (
    <div style={{ display: 'flex', flex: 1, width: '100%', minHeight: 0, position: 'relative' }}>
      {/* Map Area */}
      <div style={{ flex: 1, position: 'relative' }}>
        <NavigationMap 
          origin={routing.origin ? [routing.origin.lat, routing.origin.lon] : null}
          destination={routing.destination ? [routing.destination.lat, routing.destination.lon] : null}
          candidates={activeResponse?.candidates || []}
          selectedCandidateId={selectedCandidateId}
          onCandidateSelect={handleCandidateSelect}
          onMapLoaded={setMap}
          isLoading={false}
        />
      </div>

      {/* Floating Panel */}
      <div 
        className="equilibrium-panel-container"
        style={{
          position: 'absolute',
          top: 16,
          left: 16,
          width: 'clamp(320px, 30vw, 420px)',
          zIndex: 10,
          display: 'flex',
          flexDirection: 'column',
          gap: 'var(--sp-4)',
          maxHeight: 'calc(100vh - 100px)',
          overflowY: 'auto',
          pointerEvents: 'none'
        }}
      >
        <div className="card" style={{ pointerEvents: 'auto', padding: 'var(--sp-4)' }}>
          <h2 style={{ fontSize: 'var(--text-lg)', marginBottom: 'var(--sp-2)' }}>Shared-road allocation</h2>
          
          {routing.data ? (
            <EquilibriumPanel />
          ) : (
            <div style={{ marginTop: 'var(--sp-4)' }}>
              <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', marginBottom: 'var(--sp-4)' }}>
                Plan a route first before running the allocation simulation.
              </p>
              <Link to="/navigate" className="btn-primary" style={{ display: 'block', textAlign: 'center' }}>
                Plan Route
              </Link>
            </div>
          )}
        </div>
      </div>

      <style>{`
        @media (max-width: 768px) {
          .equilibrium-panel-container {
            top: auto !important;
            bottom: 0 !important;
            left: 0 !important;
            right: 0 !important;
            width: 100% !important;
            max-height: 50vh !important;
            overflow-y: auto;
            background: var(--surface-overlay);
            backdrop-filter: blur(20px);
            padding: var(--sp-4);
            border-top: 1px solid var(--border-default);
          }
          .equilibrium-panel-container > div {
            border: none !important;
            background: transparent !important;
            padding: 0 !important;
          }
        }
      `}</style>
    </div>
  );
}
