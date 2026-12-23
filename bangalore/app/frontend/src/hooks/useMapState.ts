import { useState, useCallback, useRef, useEffect } from 'react';
import maplibregl from 'maplibre-gl';
import { boundsFromRoute } from '../lib/geo';

export function useMapState() {
  const [mapLoaded, setMapLoaded] = useState(false);
  const mapInstanceRef = useRef<maplibregl.Map | null>(null);
  const [pendingRoute, setPendingRoute] = useState<[number, number][] | null>(null);

  const fitToRoute = useCallback((route: [number, number][]) => {
    if (!mapInstanceRef.current || !route || route.length === 0) {
      setPendingRoute(route);
      return;
    }
    const bounds = boundsFromRoute(route);
    if (bounds) {
      const isMobile = window.innerWidth <= 768;
      mapInstanceRef.current.fitBounds(bounds, {
        padding: isMobile
          ? { top: 50, bottom: Math.min(window.innerHeight * 0.5, 400), left: 50, right: 50 }
          : { top: 100, bottom: 100, left: Math.min(window.innerWidth * 0.35, 450), right: 100 },
        duration: 700
      });
    }
  }, []);

  const setMap = useCallback((map: maplibregl.Map) => {
    mapInstanceRef.current = map;
    setMapLoaded(true);
  }, []);

  useEffect(() => {
    if (mapLoaded && pendingRoute && mapInstanceRef.current) {
      fitToRoute(pendingRoute);
      setPendingRoute(null);
    }
  }, [mapLoaded, pendingRoute, fitToRoute]);

  return {
    mapLoaded,
    setMapLoaded,
    mapInstance: mapInstanceRef.current,
    setMap,
    fitToRoute,
  };
}
