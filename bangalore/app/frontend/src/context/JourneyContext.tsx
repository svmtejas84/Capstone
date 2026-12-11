import { createContext, ReactNode, useContext, useMemo, useSyncExternalStore } from 'react';
import { RouteRequest, RouteResponse, TransportMode } from '../api/client';
import { ActiveJourneyState, journeyRuntime, RouteLocation } from '../runtime/JourneyRuntime';

interface JourneyContextType extends ActiveJourneyState {
  setOrigin: (origin: RouteLocation) => void;
  setDestination: (destination: RouteLocation) => void;
  setMode: (mode: TransportMode) => void;
  setRouteData: (data: RouteResponse | null) => void;
  setSelectedCandidateId: (id: string | null) => void;
  setRoutingLoading: (loading: boolean) => void;
  setRoutingError: (error: string | null) => void;
  clearJourney: () => void;
  planRoute: (request: RouteRequest) => Promise<RouteResponse | null>;
  runEquilibrium: (counts: Record<TransportMode, number>) => Promise<void>;
  startLiveAir: () => void;
}

const JourneyContext = createContext<JourneyContextType | undefined>(undefined);

export function JourneyProvider({ children }: { children: ReactNode }) {
  const state = useSyncExternalStore(journeyRuntime.subscribe, journeyRuntime.getSnapshot);
  const value = useMemo<JourneyContextType>(() => ({
    ...state,
    setOrigin: journeyRuntime.setOrigin,
    setDestination: journeyRuntime.setDestination,
    setMode: journeyRuntime.setMode,
    // State transitions are centralized in the runtime. These two are kept for
    // compatibility with existing view components and intentionally no-op.
    setRouteData: () => {},
    setRoutingLoading: () => {},
    setRoutingError: () => {},
    setSelectedCandidateId: journeyRuntime.setSelectedCandidateId,
    clearJourney: journeyRuntime.clearJourney,
    planRoute: journeyRuntime.planRoute.bind(journeyRuntime),
    runEquilibrium: journeyRuntime.runEquilibrium.bind(journeyRuntime),
    startLiveAir: journeyRuntime.startLiveAir,
  }), [state]);

  return <JourneyContext.Provider value={value}>{children}</JourneyContext.Provider>;
}

export function useJourneyContext() {
  const context = useContext(JourneyContext);
  if (!context) throw new Error('useJourneyContext must be used within a JourneyProvider');
  return context;
}
