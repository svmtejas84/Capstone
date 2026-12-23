import { useCallback } from 'react';
import { RouteRequest } from '../api/client';
import { useJourneyContext } from '../context/JourneyContext';

export function useRouteResult() {
  const context = useJourneyContext();

  const fetchRoute = useCallback(async (request: RouteRequest) => {
    return context.planRoute(request);
  }, [context.planRoute]);

  return {
    ...context.routing,
    setOrigin: context.setOrigin,
    setDestination: context.setDestination,
    setMode: context.setMode,
    setRouteData: context.setRouteData,
    setSelectedCandidateId: context.setSelectedCandidateId,
    fetchRoute,
    clearRoute: context.clearJourney
  };
}
