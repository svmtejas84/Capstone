import { useJourneyContext } from '../context/JourneyContext';

export function usePlumeStream() {
  const { liveAir } = useJourneyContext();
  return { 
    data: liveAir.data, 
    loading: liveAir.status === 'polling' && !liveAir.data, 
    error: liveAir.error, 
    lastUpdated: liveAir.lastUpdated 
  };
}
