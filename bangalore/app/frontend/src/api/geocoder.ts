import { geocode, GeocodeResult } from './client';

export type { GeocodeResult };

/** Place search inside Bengaluru, answered by the backend (local gazetteer, then bounded Nominatim). */
export async function searchLocation(query: string): Promise<GeocodeResult[]> {
  if (!query || query.trim().length < 2) return [];
  try {
    return (await geocode(query.trim())).results;
  } catch {
    return [];
  }
}
