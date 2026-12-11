import { RouteResponse } from '../api/client';

/**
 * Validates that an object parsed from sessionStorage looks like a valid RouteResponse.
 * This prevents the app from crashing on malformed or outdated local state.
 */
export function isValidRouteResponse(data: any): data is RouteResponse {
  if (!data || typeof data !== 'object') return false;
  
  if (!Array.isArray(data.candidates) || data.candidates.length === 0) return false;
  
  if (typeof data.stake_hash !== 'string') return false;
  
  // Check that the first candidate at least has the required numeric fields
  const first = data.candidates[0];
  if (
    typeof first.distance_m !== 'number' ||
    typeof first.travel_time_s !== 'number' ||
    typeof first.dose_ug !== 'number' ||
    typeof first.mean_concentration_ug_m3 !== 'number'
  ) {
    return false;
  }
  
  return true;
}

export const STORAGE_KEY = 'utn_latest_route';
