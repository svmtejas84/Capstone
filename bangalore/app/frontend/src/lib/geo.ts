/* ============================================================
   GEO.TS — Coordinate Conversion Utilities
   Backend: [latitude, longitude]
   MapLibre: [longitude, latitude]
   ============================================================ */

/**
 * Converts backend coordinate [lat, lon] to MapLibre coordinate [lon, lat]
 */
export function toMapCoord(coord: [number, number]): [number, number] {
  return [coord[1], coord[0]];
}

/**
 * Converts MapLibre coordinate [lon, lat] to backend coordinate [lat, lon]
 */
export function toBackendCoord(coord: [number, number]): [number, number] {
  return [coord[1], coord[0]];
}

/**
 * Converts an array of backend route coordinates to MapLibre route coordinates
 */
export function routeToGeoJSON(route: [number, number][]): [number, number][] {
  return route.map(toMapCoord);
}

/**
 * Calculates the bounding box of a route (in MapLibre [lon, lat] coordinates)
 * Returns [minLon, minLat, maxLon, maxLat] for fitBounds
 */
export function boundsFromRoute(route: [number, number][]): [number, number, number, number] | null {
  if (!route || route.length === 0) return null;
  
  let minLat = Infinity, maxLat = -Infinity;
  let minLon = Infinity, maxLon = -Infinity;
  
  for (const [lat, lon] of route) {
    if (lat < minLat) minLat = lat;
    if (lat > maxLat) maxLat = lat;
    if (lon < minLon) minLon = lon;
    if (lon > maxLon) maxLon = lon;
  }
  
  return [minLon, minLat, maxLon, maxLat];
}

// Bengaluru default center
export const BANGALORE_CENTER_BACKEND: [number, number] = [12.9716, 77.5946];
