/* Finished trips, kept on this device only (last 25). */
import type { TransportMode } from '../api/client';

export interface TripRecord {
  name: string;
  mode: TransportMode;
  start: number;
  end: number;
  distance_m: number;
  dose_ug: number;
  mean_pm25: number | null;
  simulated: boolean;
}

const KEY = 'fudge.trips';

export function loadTrips(): TripRecord[] {
  try {
    return JSON.parse(localStorage.getItem(KEY) || '[]');
  } catch {
    return [];
  }
}

export function saveTrip(t: TripRecord): void {
  const trips = loadTrips().filter(x => x.start !== t.start);
  trips.unshift(t);
  localStorage.setItem(KEY, JSON.stringify(trips.slice(0, 25)));
}
