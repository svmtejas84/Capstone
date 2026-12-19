/* ============================================================
   SAMSUNG HEALTH (through Health Connect)

   Samsung Health shares workouts and heart rate with other apps through
   Android's Health Connect (Samsung Health > Settings > Health Connect).
   The native side is android/app/src/main/java/app/fudgerouting/health/
   FudgeHealthPlugin.kt. On the web every call reports "not available".
   ============================================================ */
import { registerPlugin } from '@capacitor/core';
import { isNative } from './platform';
import type { TransportMode } from '../api/client';

export interface HealthStatus {
  healthConnect: 'available' | 'update_required' | 'unavailable';
  samsungHealthInstalled: boolean;
  manufacturer?: string;
  model?: string;
  granted: string[];
  allGranted: boolean;
}

export interface HealthTripPoint { t: string; lat: number; lon: number; alt?: number | null; acc?: number | null }

interface FudgeHealthPlugin {
  status(): Promise<HealthStatus>;
  requestHealthAccess(): Promise<{ granted: string[]; allGranted: boolean }>;
  openSettings(): Promise<void>;
  openSamsungHealth(): Promise<void>;
  saveTrip(opts: { title: string; notes?: string; activity: string; start: string; end: string; distance_m: number; points: HealthTripPoint[] }): Promise<{ ids: string[]; routePoints: number }>;
  readHeartRate(opts: { start: string; end?: string }): Promise<{ samples: { t: string; bpm: number; source: string }[]; latest: number | null; latestAt: string | null }>;
}

const FudgeHealth = registerPlugin<FudgeHealthPlugin>('FudgeHealth');

const UNAVAILABLE: HealthStatus = { healthConnect: 'unavailable', samsungHealthInstalled: false, granted: [], allGranted: false };

export const healthAvailable = () => isNative();

export async function healthStatus(): Promise<HealthStatus> {
  if (!isNative()) return UNAVAILABLE;
  try {
    return await FudgeHealth.status();
  } catch {
    return UNAVAILABLE;
  }
}

export const requestHealthPermissions = () => FudgeHealth.requestHealthAccess();
export const openHealthConnect = () => FudgeHealth.openSettings();
export const openSamsungHealth = () => FudgeHealth.openSamsungHealth();

export function healthActivity(mode: TransportMode): string {
  return mode === 'cyclist' ? 'biking' : mode === 'jogger' ? 'walking' : 'other';
}

export async function saveTripToHealth(opts: {
  title: string; notes: string; mode: TransportMode; startMs: number; endMs: number; distance_m: number;
  points: { lat: number; lon: number; t: number; alt?: number | null; acc?: number | null }[];
}) {
  return FudgeHealth.saveTrip({
    title: opts.title,
    notes: opts.notes,
    activity: healthActivity(opts.mode),
    start: new Date(opts.startMs).toISOString(),
    end: new Date(opts.endMs).toISOString(),
    distance_m: opts.distance_m,
    points: opts.points.map(p => ({ t: new Date(p.t * 1000).toISOString(), lat: p.lat, lon: p.lon, alt: p.alt ?? null, acc: p.acc ?? null })),
  });
}

export async function latestHeartRate(sinceMs: number): Promise<number | null> {
  if (!isNative()) return null;
  try {
    const r = await FudgeHealth.readHeartRate({ start: new Date(sinceMs).toISOString() });
    return r.latest ?? null;
  } catch {
    return null;
  }
}
