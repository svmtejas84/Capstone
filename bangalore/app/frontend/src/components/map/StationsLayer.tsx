import { useEffect } from 'react';
import maplibregl from 'maplibre-gl';
import { StationPoint } from '../../api/client';
import { pm25Band, pm25ColorExpression } from '../../lib/airQuality';
import { formatIst } from '../../lib/time';

const SRC = 'stations';

const SOURCE_NAME: Record<string, string> = {
  openaq: 'OpenAQ', waqi: 'WAQI', 'open-meteo-aq': 'Open-Meteo CAMS', 'research-snapshot': 'Research snapshot',
};

/** Monitor and model-grid points, coloured by PM2.5, with a popup naming the source and observation time. */
export function StationsLayer({ map, stations, visible }: { map: maplibregl.Map; stations: StationPoint[]; visible: boolean }) {
  useEffect(() => {
    const gj: GeoJSON.FeatureCollection = {
      type: 'FeatureCollection',
      features: stations.map(s => ({
        type: 'Feature',
        properties: { ...s, ground: s.kind === 'ground' ? 1 : 0, label: Math.round(s.pm25).toString() },
        geometry: { type: 'Point', coordinates: [s.lon, s.lat] },
      })),
    };
    const src = map.getSource(SRC) as maplibregl.GeoJSONSource | undefined;
    if (src) src.setData(gj);
    else {
      map.addSource(SRC, { type: 'geojson', data: gj });
      map.addLayer({ id: 'stations-circle', type: 'circle', source: SRC, paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 10, ['case', ['==', ['get', 'ground'], 1], 9, 6], 15, ['case', ['==', ['get', 'ground'], 1], 16, 10]],
        'circle-color': pm25ColorExpression('pm25') as never,
        'circle-opacity': ['case', ['==', ['get', 'ground'], 1], 0.95, 0.45],
        'circle-stroke-color': '#FBF9F3', 'circle-stroke-width': 2,
      } });
      if (map.getStyle().glyphs) map.addLayer({ id: 'stations-label', type: 'symbol', source: SRC, filter: ['==', ['get', 'ground'], 1],
        layout: { 'text-field': ['get', 'label'], 'text-size': 11, 'text-font': ['Noto Sans Bold', 'Open Sans Bold'], 'text-allow-overlap': true },
        paint: { 'text-color': '#FFFFFF', 'text-halo-color': 'rgba(0,0,0,0.25)', 'text-halo-width': 0.6 } });
      const popup = new maplibregl.Popup({ closeButton: true, maxWidth: '280px' });
      map.on('click', 'stations-circle', (e) => {
        const p = e.features?.[0]?.properties as Record<string, string | number> | undefined;
        if (!p) return;
        const band = pm25Band(Number(p.pm25));
        popup.setLngLat(e.lngLat).setHTML(
          `<div style="font-weight:600;margin-bottom:2px">${p.name}</div>
           <div><b style="color:${band.color}">${Number(p.pm25).toFixed(1)} µg/m³</b> PM2.5 · ${band.label}</div>
           <div style="color:#4D5A5E;font-size:12px;margin-top:4px">${SOURCE_NAME[String(p.source)] ?? p.source} · ${Number(p.ground) ? 'ground monitor' : 'model grid'}<br/>
           Observed ${p.observed_at && p.observed_at !== 'null' ? formatIst(String(p.observed_at), true) : 'time not recorded'}</div>`,
        ).addTo(map);
      });
      map.on('mouseenter', 'stations-circle', () => { map.getCanvas().style.cursor = 'pointer'; });
      map.on('mouseleave', 'stations-circle', () => { map.getCanvas().style.cursor = ''; });
    }
  }, [map, stations]);

  useEffect(() => {
    for (const id of ['stations-circle', 'stations-label']) {
      if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', visible ? 'visible' : 'none');
    }
  }, [map, visible]);

  return null;
}
