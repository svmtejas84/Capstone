import { useEffect, useRef, useState } from 'react';
import maplibregl from 'maplibre-gl';
import { loadPaperStyle } from '../lib/mapStyle';
import { BANGALORE_CENTER_BACKEND, toMapCoord } from '../lib/geo';

/** Creates a MapLibre map on the paper style; tells the caller when it is ready and whether vector tiles loaded. */
export function usePaperMap(onLoaded?: (map: maplibregl.Map) => void) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const [ready, setReady] = useState(false);
  const [online, setOnline] = useState(true);

  useEffect(() => {
    let cancelled = false;
    let map: maplibregl.Map | null = null;
    const handleFlyTo = (e: Event) => {
      const detail = (e as CustomEvent).detail;
      if (map && detail?.center) map.flyTo({ center: detail.center, zoom: detail.zoom || 14, essential: true });
    };

    loadPaperStyle().then(({ style, online: tiles }) => {
      if (cancelled || !containerRef.current) return;
      setOnline(tiles);
      map = new maplibregl.Map({
        container: containerRef.current,
        style,
        center: toMapCoord(BANGALORE_CENTER_BACKEND),
        zoom: 12,
        minZoom: 9.5,
        maxBounds: [[77.25, 12.65], [77.98, 13.32]],
        attributionControl: { compact: true },
      });
      mapRef.current = map;
      map.on('load', () => {
        if (cancelled) return;
        setReady(true);
        onLoaded?.(map!);
      });
      window.addEventListener('map-fly-to', handleFlyTo);
    });

    return () => {
      cancelled = true;
      window.removeEventListener('map-fly-to', handleFlyTo);
      map?.remove();
      mapRef.current = null;
      setReady(false);
    };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return { containerRef, mapRef, ready, online };
}
