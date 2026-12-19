import { Geolocation } from '@capacitor/geolocation';
import { isNative } from './platform';
import { BANGALORE_CENTER_BACKEND } from './geo';

export type Fix = { lat: number; lon: number; accuracy: number | null };

/** Routing only covers Bengaluru; anything further than this from the centre is outside the road graph. */
const CITY_RADIUS_KM = 40;

export function kmFromCity(lat: number, lon: number): number {
  const [clat, clon] = BANGALORE_CENTER_BACKEND;
  const r = Math.PI / 180;
  const a = Math.sin((lat - clat) * r / 2) ** 2 + Math.cos(lat * r) * Math.cos(clat * r) * Math.sin((lon - clon) * r / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(a));
}

function webFix(opts: PositionOptions): Promise<GeolocationPosition> {
  return new Promise((resolve, reject) => navigator.geolocation.getCurrentPosition(resolve, reject, opts));
}

function explain(e: unknown): Error {
  const err = e as GeolocationPositionError;
  if (err && err.code === 1) {
    return new Error('Location is blocked for this site. Click the icon at the left of the address bar, set Location to Allow, then try again.');
  }
  if (err && err.code === 3) return new Error('Your location took too long to arrive. Check that Location is on in your computer or phone settings, then try again.');
  return new Error('Your device could not work out where you are. Turn on Location (and Wi-Fi on a laptop), or drop a pin on the map.');
}

/**
 * One position fix with clear errors. On the web it tries a precise fix first, then falls back to a
 * coarse one (laptops without GPS often time out on high accuracy but answer from Wi-Fi quickly).
 */
export async function locate(opts: { requireCity?: boolean } = {}): Promise<Fix> {
  let fix: Fix;
  if (isNative()) {
    const perm = await Geolocation.checkPermissions().catch(() => null);
    if (!perm || perm.location !== 'granted') {
      const asked = await Geolocation.requestPermissions().catch(() => null);
      if (!asked || asked.location === 'denied') throw new Error('Fudge Routing has no location permission. Allow it in Android Settings > Apps > Fudge Routing > Permissions.');
    }
    try {
      const p = await Geolocation.getCurrentPosition({ enableHighAccuracy: true, timeout: 15000 });
      fix = { lat: p.coords.latitude, lon: p.coords.longitude, accuracy: p.coords.accuracy ?? null };
    } catch {
      throw new Error('Could not get a GPS fix. Check that Location is on, then try again.');
    }
  } else {
    if (!window.isSecureContext) {
      throw new Error(`Browsers only share location with https or localhost pages. Open http://localhost:${location.port || '5173'} on this computer instead of ${location.hostname}.`);
    }
    if (!navigator.geolocation) throw new Error('This browser cannot share its location. Drop a pin on the map instead.');
    const state = await navigator.permissions?.query({ name: 'geolocation' as PermissionName }).then(s => s.state).catch(() => null);
    if (state === 'denied') throw explain({ code: 1 });
    let p: GeolocationPosition;
    try {
      p = await webFix({ enableHighAccuracy: true, timeout: 8000, maximumAge: 0 });
    } catch (e) {
      if ((e as GeolocationPositionError).code === 1) throw explain(e);
      try {
        p = await webFix({ enableHighAccuracy: false, timeout: 20000, maximumAge: 600000 });
      } catch (e2) {
        throw explain(e2);
      }
    }
    fix = { lat: p.coords.latitude, lon: p.coords.longitude, accuracy: p.coords.accuracy ?? null };
  }
  if (opts.requireCity) {
    const km = kmFromCity(fix.lat, fix.lon);
    if (km > CITY_RADIUS_KM) {
      throw new Error(`You appear to be ${Math.round(km)} km from Bengaluru, and routes only cover the city. Search for a place or drop a pin instead.`);
    }
  }
  return fix;
}
