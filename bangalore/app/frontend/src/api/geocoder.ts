import { geocode, geocodePlace, GeocodeResult, Place, reverseGeocode } from './client';

export type { GeocodeResult, Place };

/* Place search inside Bengaluru. The backend uses Google Maps (Places Autocomplete,
   Place Details, Geocoding) when GOOGLE_MAPS_API_KEY is set, and the local gazetteer
   plus OpenStreetMap otherwise. Routing itself always runs on the OSM road graph. */

let session: string | null = null;

/** Google bills an autocomplete session (typing + one place lookup) as one request. */
function sessionToken(): string {
  if (!session) session = typeof crypto !== 'undefined' && 'randomUUID' in crypto ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`;
  return session;
}

export async function searchLocation(query: string, near?: [number, number] | null): Promise<{ results: GeocodeResult[]; provider: 'google' | 'osm' }> {
  if (!query || query.trim().length < 2) return { results: [], provider: 'osm' };
  try {
    const r = await geocode(query.trim(), sessionToken(), near);
    return { results: r.results, provider: r.provider };
  } catch {
    return { results: [], provider: 'osm' };
  }
}

/** Turn a suggestion into a point. Google suggestions carry no coordinates until resolved. */
export async function resolveLocation(r: GeocodeResult): Promise<Place> {
  if (r.lat != null && r.lon != null) return { display_name: r.display_name, lat: r.lat, lon: r.lon, source: r.source };
  if (!r.place_id) throw new Error('This suggestion has no location.');
  const place = await geocodePlace(r.place_id, sessionToken());
  session = null; // the session ends with the place lookup
  return { ...place, display_name: r.display_name || place.display_name };
}

/** A readable name for a point (GPS position or dropped pin). */
export async function nameForPoint(lat: number, lon: number, fallback: string): Promise<string> {
  try {
    const r = await reverseGeocode(lat, lon);
    return r.source === 'coordinates' ? fallback : r.display_name;
  } catch {
    return fallback;
  }
}
