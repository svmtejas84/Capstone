import { Link } from 'react-router-dom';
import { BarChart3 } from 'lucide-react';
import { RoutePlanner } from '../components/routing/RoutePlanner';
import { NavigationMap } from '../components/map/NavigationMap';
import { RouteResultPanel } from '../components/routing/RouteResultPanel';
import { useRouteResult } from '../hooks/useRouteResult';
import { RouteRequest } from '../api/client';
import { MapErrorBoundary } from '../components/common/MapErrorBoundary';

export function NavigatePage() {
  const { fetchRoute, data, loading, error, origin, destination, selectedCandidateId, setSelectedCandidateId } = useRouteResult();

  const handlePlanRoute = async (request: RouteRequest) => {
    setSelectedCandidateId(null);
    const response = await fetchRoute(request);
    if (response) setSelectedCandidateId(response.stable_corridor_id);
  };

  const flyTo = (lat: number, lon: number) => {
    window.dispatchEvent(new CustomEvent('map-fly-to', { detail: { center: [lon, lat], zoom: 14 } }));
  };

  return (
    <div style={{ display: 'flex', flex: 1, width: '100%', minHeight: 0, position: 'relative', overflow: 'hidden' }}>
      <div style={{ position: 'absolute', inset: 0 }}>
        <MapErrorBoundary>
          <NavigationMap
            origin={origin ? [origin.lat, origin.lon] : null}
            destination={destination ? [destination.lat, destination.lon] : null}
            candidates={data?.candidates || []}
            selectedCandidateId={selectedCandidateId}
            onCandidateSelect={setSelectedCandidateId}
            isLoading={loading}
          />
        </MapErrorBoundary>
      </div>

      <div className="side-panel">
        <RoutePlanner onPlanRoute={handlePlanRoute} onLocationSelect={flyTo} isLoading={loading} error={error} />
        {data && (
          <>
            <RouteResultPanel response={data} selectedCandidateId={selectedCandidateId} onCandidateSelect={setSelectedCandidateId} />
            <Link to="/insights" className="card" style={{ padding: '12px 16px', display: 'flex', alignItems: 'center', gap: 8, fontWeight: 600, fontSize: 'var(--text-sm)' }}>
              <BarChart3 size={16} color="var(--accent)" /> Compare these routes in detail
            </Link>
          </>
        )}
      </div>
    </div>
  );
}
