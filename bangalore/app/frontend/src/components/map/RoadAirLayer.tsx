import { useEffect, useRef } from 'react';
import maplibregl from 'maplibre-gl';
import { getNetworkAir, NetworkAirResponse } from '../../api/client';
import { firstLabelLayer, PAPER } from '../../lib/mapStyle';
import { pm25ColorExpression } from '../../lib/airQuality';

/* Bengaluru's streets from the backend road graph:
   - as the base road drawing when vector tiles are unavailable (offline paper map);
   - as a Google-traffic-style PM2.5 overlay ("air on every road"). */

interface Props {
  map: maplibregl.Map;
  online: boolean;          // vector basemap loaded: skip drawing our own base roads
  showAir: boolean;
  airOpacity?: number;
  dataKey?: string | null;  // refetch when the live data changes
  detailStreets?: boolean;  // load every street in view when zoomed in
}

const SRC = 'roads-air';
const SRC_DETAIL = 'roads-air-detail';
const RANK: Record<string, number> = {
  motorway: 0, motorway_link: 0, trunk: 0, trunk_link: 0, primary: 1, primary_link: 1,
  secondary: 2, secondary_link: 2, tertiary: 3, tertiary_link: 3,
};

function toGeoJSON(data: NetworkAirResponse): GeoJSON.FeatureCollection {
  return {
    type: 'FeatureCollection',
    features: data.segments.map(([la1, lo1, la2, lo2, pm, cls]) => ({
      type: 'Feature',
      properties: { pm25: pm, rank: RANK[data.classes[cls]] ?? 4 },
      geometry: { type: 'LineString', coordinates: [[lo1, la1], [lo2, la2]] },
    })),
  };
}

const width = (base: number) => ['interpolate', ['exponential', 1.6], ['zoom'],
  10, ['match', ['get', 'rank'], 0, base * 1.6, 1, base * 1.2, 2, base, 3, base * 0.6, base * 0.35],
  16, ['match', ['get', 'rank'], 0, base * 9, 1, base * 7.5, 2, base * 6.5, 3, base * 5, base * 3.5]];

function beforeId(map: maplibregl.Map): string | undefined {
  if (map.getLayer('route-layer-casing')) return 'route-layer-casing';
  return firstLabelLayer(map);
}

function ensureLayers(map: maplibregl.Map, src: string, online: boolean, suffix: string) {
  const before = beforeId(map);
  if (!online && !map.getLayer(`paper-casing${suffix}`)) {
    map.addLayer({ id: `paper-casing${suffix}`, type: 'line', source: src, layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: { 'line-color': ['match', ['get', 'rank'], 0, PAPER.highwayCasing, PAPER.roadCasing], 'line-width': width(1.35) as never } }, before);
    map.addLayer({ id: `paper-road${suffix}`, type: 'line', source: src, layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: { 'line-color': ['match', ['get', 'rank'], 0, PAPER.highway, PAPER.road], 'line-width': width(1) as never } }, before);
  }
  if (!map.getLayer(`air${suffix}`)) {
    map.addLayer({ id: `air${suffix}`, type: 'line', source: src, layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: { 'line-color': pm25ColorExpression('pm25') as never, 'line-width': width(0.55) as never, 'line-opacity': 0.85 } }, before);
  }
}

export function RoadAirLayer({ map, online, showAir, airOpacity = 0.85, dataKey, detailStreets = false }: Props) {
  const detailTimer = useRef<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    getNetworkAir().then(data => {
      if (cancelled || !map.getStyle()) return;
      const gj = toGeoJSON(data);
      const src = map.getSource(SRC) as maplibregl.GeoJSONSource | undefined;
      if (src) src.setData(gj);
      else map.addSource(SRC, { type: 'geojson', data: gj });
      ensureLayers(map, SRC, online, '');
      map.setLayoutProperty('air', 'visibility', showAir ? 'visible' : 'none');
    }).catch(() => {});
    return () => { cancelled = true; };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [map, online, dataKey]);

  useEffect(() => {
    for (const id of ['air', 'air-detail']) {
      if (map.getLayer(id)) {
        map.setLayoutProperty(id, 'visibility', showAir ? 'visible' : 'none');
        map.setPaintProperty(id, 'line-opacity', airOpacity);
      }
    }
  }, [map, showAir, airOpacity]);

  useEffect(() => {
    if (!detailStreets) return;
    const load = () => {
      if (detailTimer.current) window.clearTimeout(detailTimer.current);
      detailTimer.current = window.setTimeout(() => {
        if (map.getZoom() < 14.5) return;
        const b = map.getBounds();
        getNetworkAir([b.getSouth(), b.getWest(), b.getNorth(), b.getEast()]).then(data => {
          if (!map.getStyle()) return;
          const gj = toGeoJSON({ ...data, segments: data.segments.filter(s => (RANK[data.classes[s[5]]] ?? 4) === 4) });
          const src = map.getSource(SRC_DETAIL) as maplibregl.GeoJSONSource | undefined;
          if (src) src.setData(gj);
          else map.addSource(SRC_DETAIL, { type: 'geojson', data: gj });
          ensureLayers(map, SRC_DETAIL, online, '-detail');
          map.setLayoutProperty('air-detail', 'visibility', showAir ? 'visible' : 'none');
          map.setPaintProperty('air-detail', 'line-opacity', airOpacity);
        }).catch(() => {});
      }, 350);
    };
    map.on('moveend', load);
    load();
    return () => { map.off('moveend', load); if (detailTimer.current) window.clearTimeout(detailTimer.current); };
  }, [map, detailStreets, online, showAir, airOpacity, dataKey]);

  return null;
}
