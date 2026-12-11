/* ============================================================
   PAPER BASEMAP
   Loads a vector style (OpenFreeMap Positron by default) and
   recolours every layer to a warm paper palette with white roads
   and soft-blue water, the way a Google map reads. If the style
   cannot be fetched (offline), returns a bare paper background;
   the app then draws Bengaluru's streets itself from the backend
   road graph (see RoadAirLayer), so the map is never empty.
   ============================================================ */
import type { StyleSpecification, LayerSpecification } from 'maplibre-gl';

export const PAPER = {
  background: '#ECE6D6',
  landuse: '#E6E0CD',
  park: '#DCE6C6',
  wood: '#D3E0BD',
  water: '#BFD7DF',
  building: '#E0D9C6',
  buildingOutline: '#D3CBB5',
  road: '#FFFFFF',
  roadCasing: '#D8D0BC',
  highway: '#F6E3B0',
  highwayCasing: '#DDBE84',
  rail: '#C9C2AE',
  boundary: '#B9B29E',
  label: '#4A5459',
  labelMajor: '#28343A',
  halo: '#F4F0E4',
};

const DEFAULT_STYLE_URL = 'https://tiles.openfreemap.org/styles/positron';

export interface PaperStyle { style: StyleSpecification; online: boolean; }

const offlineStyle = (): StyleSpecification => ({
  version: 8,
  name: 'paper-offline',
  sources: {},
  layers: [{ id: 'background', type: 'background', paint: { 'background-color': PAPER.background } }],
});

function recolor(layer: LayerSpecification): LayerSpecification {
  const l = { ...layer, paint: { ...(layer as { paint?: Record<string, unknown> }).paint } } as LayerSpecification & { paint: Record<string, unknown>; 'source-layer'?: string };
  const sl = (l['source-layer'] || '').toLowerCase();
  const id = l.id.toLowerCase();
  switch (l.type) {
    case 'background':
      l.paint['background-color'] = PAPER.background;
      break;
    case 'fill':
      if (sl === 'water' || id.includes('water')) l.paint['fill-color'] = PAPER.water;
      else if (sl === 'park' || id.includes('park')) l.paint['fill-color'] = PAPER.park;
      else if (id.includes('wood') || id.includes('forest') || id.includes('grass') || sl === 'landcover') l.paint['fill-color'] = PAPER.wood;
      else if (sl === 'building' || id.includes('building')) { l.paint['fill-color'] = PAPER.building; l.paint['fill-outline-color'] = PAPER.buildingOutline; }
      else if (sl === 'aeroway') l.paint['fill-color'] = PAPER.landuse;
      else l.paint['fill-color'] = PAPER.landuse;
      delete l.paint['fill-pattern'];
      break;
    case 'line':
      if (sl === 'waterway' || id.includes('water')) l.paint['line-color'] = PAPER.water;
      else if (sl === 'boundary' || id.includes('boundary')) l.paint['line-color'] = PAPER.boundary;
      else if (id.includes('rail') || id.includes('transit')) l.paint['line-color'] = PAPER.rail;
      else if (sl === 'transportation' || id.includes('road') || id.includes('highway') || id.includes('bridge') || id.includes('tunnel')) {
        const major = /motorway|trunk/.test(id);
        const casing = id.includes('casing') || id.includes('outline');
        l.paint['line-color'] = casing ? (major ? PAPER.highwayCasing : PAPER.roadCasing) : (major ? PAPER.highway : PAPER.road);
      }
      break;
    case 'symbol':
      l.paint['text-color'] = /place|city|town|capital|country/.test(id) ? PAPER.labelMajor : PAPER.label;
      l.paint['text-halo-color'] = PAPER.halo;
      l.paint['text-halo-width'] = 1.4;
      break;
    default:
      break;
  }
  return l;
}

let cached: Promise<PaperStyle> | null = null;

export function loadPaperStyle(): Promise<PaperStyle> {
  if (cached) return cached;
  const url = import.meta.env.VITE_MAP_STYLE_URL || DEFAULT_STYLE_URL;
  cached = (async () => {
    try {
      const ctrl = new AbortController();
      const timeout = window.setTimeout(() => ctrl.abort(), 5000);
      const res = await fetch(url, { signal: ctrl.signal });
      window.clearTimeout(timeout);
      if (!res.ok) throw new Error(String(res.status));
      const style = (await res.json()) as StyleSpecification;
      return { style: { ...style, layers: style.layers.map(recolor) }, online: true };
    } catch {
      return { style: offlineStyle(), online: false };
    }
  })();
  return cached;
}

/** First symbol layer: our data layers go underneath map labels. */
export function firstLabelLayer(map: { getStyle: () => StyleSpecification }): string | undefined {
  return map.getStyle().layers.find(l => l.type === 'symbol')?.id;
}
