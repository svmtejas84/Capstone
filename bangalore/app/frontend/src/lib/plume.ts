import { WakePayload } from '../api/client';

type Coordinate = [number, number];

function isCoordinate(value: unknown): value is Coordinate {
  return Array.isArray(value)
    && value.length >= 2
    && typeof value[0] === 'number'
    && Number.isFinite(value[0])
    && typeof value[1] === 'number'
    && Number.isFinite(value[1]);
}

function closeRing(ring: Coordinate[]): Coordinate[] | null {
  if (ring.length < 3) return null;
  const first = ring[0];
  const last = ring[ring.length - 1];
  if (first[0] !== last[0] || first[1] !== last[1]) return [...ring, first];
  return ring;
}

/**
 * Normalizes the API wake into backend coordinates ([lat, lon]). The current
 * backend returns a GeoJSON Feature ([lon, lat]), while older development
 * snapshots returned a direct [lat, lon][] ring. Invalid payloads deliberately
 * render no wake rather than taking down the map.
 */
export function wakeToLatLonRing(wake: WakePayload): Coordinate[] | null {
  if (Array.isArray(wake)) return closeRing(wake.filter(isCoordinate));

  const geometry = wake?.type === 'Feature' ? wake.geometry : wake;
  if (!geometry || geometry.type !== 'Polygon' || !Array.isArray(geometry.coordinates)) return null;

  const outerRing = geometry.coordinates[0];
  if (!Array.isArray(outerRing)) return null;
  return closeRing(outerRing.filter(isCoordinate).map(([lon, lat]): Coordinate => [lat, lon]));
}

export function isPointInPolygon(point: Coordinate, ring: Coordinate[] | null): boolean {
  if (!ring || ring.length < 4) return false;

  const [x, y] = point;
  let inside = false;
  for (let index = 0, previous = ring.length - 1; index < ring.length; previous = index++) {
    const [xi, yi] = ring[index];
    const [xj, yj] = ring[previous];
    const crosses = (yi > y) !== (yj > y)
      && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi;
    if (crosses) inside = !inside;
  }
  return inside;
}
