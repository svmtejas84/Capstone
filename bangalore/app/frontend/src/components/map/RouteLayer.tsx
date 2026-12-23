import { useEffect, useRef } from 'react';
import maplibregl from 'maplibre-gl';
import { RouteCandidate } from '../../api/client';
import { routeToGeoJSON } from '../../lib/geo';
import { pm25Color } from '../../lib/airQuality';
import { firstLabelLayer } from '../../lib/mapStyle';

interface RouteLayerProps {
  map: maplibregl.Map;
  candidates: RouteCandidate[];
  selectedCandidateId: string | null;
  onSelect: (id: string) => void;
}

const SOURCE_ID = 'route-source';
const ALT_SOURCE_ID = 'route-alt-source';
const HIT_LAYER_ID = 'route-layer-hit';
const ALT_CASING = 'route-alt-casing';
const ALT_LINE = 'route-alt-line';
const CASING_LAYER_ID = 'route-layer-casing';
const LINE_LAYER_ID = 'route-layer-color';

function validRoute(route: [number, number][]): [number, number][] {
  return route.filter(point => Number.isFinite(point[0]) && Number.isFinite(point[1]));
}

/** Google-Maps-style routes: alternatives in grey, the selected route on a white casing,
    each segment coloured by its PM2.5 (CPCB bands). Click an alternative to select it. */
export function RouteLayer({ map, candidates, selectedCandidateId, onSelect }: RouteLayerProps) {
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;

  useEffect(() => {
    const before = firstLabelLayer(map);
    if (!map.getSource(SOURCE_ID)) map.addSource(SOURCE_ID, { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
    if (!map.getSource(ALT_SOURCE_ID)) map.addSource(ALT_SOURCE_ID, { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
    const lineLayout = { 'line-join': 'round', 'line-cap': 'round' } as const;
    if (!map.getLayer(ALT_CASING)) map.addLayer({ id: ALT_CASING, type: 'line', source: ALT_SOURCE_ID, layout: lineLayout,
      paint: { 'line-color': '#8C8478', 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 6, 16, 12] } }, before);
    if (!map.getLayer(ALT_LINE)) map.addLayer({ id: ALT_LINE, type: 'line', source: ALT_SOURCE_ID, layout: lineLayout,
      paint: { 'line-color': '#BDB5A8', 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 4, 16, 9] } }, before);
    if (!map.getLayer(CASING_LAYER_ID)) map.addLayer({ id: CASING_LAYER_ID, type: 'line', source: SOURCE_ID, layout: lineLayout,
      paint: { 'line-color': '#FFFFFF', 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 9, 16, 16] } }, before);
    if (!map.getLayer(LINE_LAYER_ID)) map.addLayer({ id: LINE_LAYER_ID, type: 'line', source: SOURCE_ID, layout: lineLayout,
      paint: { 'line-color': ['get', 'color'], 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 5.5, 16, 10] } }, before);
    if (!map.getLayer(HIT_LAYER_ID)) map.addLayer({ id: HIT_LAYER_ID, type: 'line', source: ALT_SOURCE_ID,
      paint: { 'line-color': 'rgba(0,0,0,0)', 'line-width': 22 } });

    const selected = candidates.find(c => c.id === selectedCandidateId) || candidates.find(c => c.recommended) || candidates[0];
    const alts: GeoJSON.Feature[] = [];
    const segs: GeoJSON.Feature[] = [];
    candidates.forEach(candidate => {
      const points = routeToGeoJSON(validRoute(candidate.route));
      if (points.length < 2) return;
      if (candidate !== selected) {
        alts.push({ type: 'Feature', properties: { id: candidate.id }, geometry: { type: 'LineString', coordinates: points } });
        return;
      }
      const tox = candidate.edge_toxicities;
      if (tox.length === points.length - 1) {
        // merge consecutive segments of the same colour to keep the layer light
        let start = 0;
        for (let i = 1; i <= tox.length; i += 1) {
          if (i === tox.length || pm25Color(tox[i]) !== pm25Color(tox[start])) {
            segs.push({ type: 'Feature', properties: { id: candidate.id, color: pm25Color(tox[start]) },
              geometry: { type: 'LineString', coordinates: points.slice(start, i + 1) } });
            start = i;
          }
        }
      } else {
        segs.push({ type: 'Feature', properties: { id: candidate.id, color: '#2B4C7E' }, geometry: { type: 'LineString', coordinates: points } });
      }
    });
    (map.getSource(SOURCE_ID) as maplibregl.GeoJSONSource).setData({ type: 'FeatureCollection', features: segs });
    (map.getSource(ALT_SOURCE_ID) as maplibregl.GeoJSONSource).setData({ type: 'FeatureCollection', features: alts });
  }, [map, candidates, selectedCandidateId]);

  useEffect(() => {
    const click = (event: maplibregl.MapLayerMouseEvent) => {
      const id = event.features?.[0]?.properties?.id;
      if (typeof id === 'string') onSelectRef.current(id);
    };
    const pointer = () => { map.getCanvas().style.cursor = 'pointer'; };
    const reset = () => { map.getCanvas().style.cursor = ''; };
    map.on('click', HIT_LAYER_ID, click);
    map.on('mouseenter', HIT_LAYER_ID, pointer);
    map.on('mouseleave', HIT_LAYER_ID, reset);
    return () => {
      map.off('click', HIT_LAYER_ID, click);
      map.off('mouseenter', HIT_LAYER_ID, pointer);
      map.off('mouseleave', HIT_LAYER_ID, reset);
    };
  }, [map]);

  return null;
}
