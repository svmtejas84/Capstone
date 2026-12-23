import { useEffect } from 'react';
import maplibregl from 'maplibre-gl';
import { PlumeResponse } from '../../api/client';
import { wakeToLatLonRing } from '../../lib/plume';
import { routeToGeoJSON } from '../../lib/geo';
import { firstLabelLayer } from '../../lib/mapStyle';

const SOURCE_ID = 'wake-source';
const FILL_LAYER_ID = 'wake-fill-layer';
const LINE_LAYER_ID = 'wake-line-layer';

/** Downwind zone of the most polluted monitor (10-minute advection horizon, from live wind). */
export function WakeLayer({ map, plume, visible }: { map: maplibregl.Map; plume: PlumeResponse; visible: boolean }) {
  useEffect(() => {
    const ring = wakeToLatLonRing(plume.wake);
    const data: GeoJSON.FeatureCollection = {
      type: 'FeatureCollection',
      features: ring ? [{ type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [routeToGeoJSON(ring)] } }] : [],
    };
    const src = map.getSource(SOURCE_ID) as maplibregl.GeoJSONSource | undefined;
    if (src) src.setData(data);
    else {
      map.addSource(SOURCE_ID, { type: 'geojson', data });
      const before = firstLabelLayer(map);
      map.addLayer({ id: FILL_LAYER_ID, type: 'fill', source: SOURCE_ID, paint: { 'fill-color': '#C5432E', 'fill-opacity': 0.12 } }, before);
      map.addLayer({ id: LINE_LAYER_ID, type: 'line', source: SOURCE_ID, paint: { 'line-color': '#C5432E', 'line-width': 1.5, 'line-dasharray': [3, 2] } }, before);
    }
  }, [map, plume.wake]);

  useEffect(() => {
    for (const id of [FILL_LAYER_ID, LINE_LAYER_ID]) {
      if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', visible ? 'visible' : 'none');
    }
  }, [map, visible]);

  return null;
}
