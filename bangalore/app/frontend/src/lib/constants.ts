/* ============================================================
   CONSTANTS — Application-wide constants
   ============================================================ */

import type { TransportMode } from '../api/client';

/** Bangalore center */
export const BANGALORE_CENTER: [number, number] = [12.9716, 77.5946];

/** Default map zoom */
export const DEFAULT_ZOOM = 12;

/** Map style URL fallback (free OSM) */
export const DEFAULT_MAP_STYLE =
  'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json';

export const LIGHT_MAP_STYLE =
  'https://basemaps.cartocdn.com/gl/positron-gl-style/style.json';

/** Human-friendly mode labels */
export const MODE_LABELS: Record<TransportMode, string> = {
  jogger: 'Walk / Jog',
  cyclist: 'Bicycle',
  two_wheeler: 'Two-wheeler',
  car: 'Car',
};

/** Mode icons (Lucide icon names) */
export const MODE_ICONS: Record<TransportMode, string> = {
  jogger: 'footprints',
  cyclist: 'bike',
  two_wheeler: 'bike',     // closest available
  car: 'car',
};

/** Route colors */
export const ROUTE_COLORS = {
  recommended: '#6EE7C8',
  alternate1: '#A9B7B1',
  alternate2: '#6B7D76',
  google: '#4285F4',
  baseline: '#AAB6B0',
};

/** Toxicity color scale */
export const TOXICITY_COLORS = {
  low: '#6EE7C8',
  moderate: '#FFC46B',
  high: '#FF7B73',
  critical: '#E95D65',
};

/** Toxicity thresholds for color mapping */
export function toxicityColor(value: number): string {
  if (value < 0.3) return TOXICITY_COLORS.low;
  if (value < 0.6) return TOXICITY_COLORS.moderate;
  if (value < 0.85) return TOXICITY_COLORS.high;
  return TOXICITY_COLORS.critical;
}

/** Plume polling interval in ms */
export const PLUME_POLL_INTERVAL = 15_000;

/** Demo coordinates (initial state only) */
export const DEMO_ORIGIN: [number, number] = [12.9352, 77.6245];
export const DEMO_DESTINATION: [number, number] = [12.9716, 77.5946];

/** Available modes */
export const TRANSPORT_MODES: TransportMode[] = [
  'jogger',
  'cyclist',
  'two_wheeler',
  'car',
];
