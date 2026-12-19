/* ============================================================
   PLATFORM — web (Vite dev server) vs the Fudge Routing Android app.

   On the web the app talks to /api on its own origin (Vite proxies it).
   In the Android app there is no local backend: the user points the app
   at a laptop running `./start.sh --lan` (or any hosted backend) once,
   and the address is remembered on the phone.
   ============================================================ */
import { Capacitor } from '@capacitor/core';

const SERVER_KEY = 'fudge.server';

export const isNative = (): boolean => Capacitor.isNativePlatform();
export const platform = (): string => Capacitor.getPlatform();

export function normaliseServer(raw: string): string {
  let s = raw.trim();
  if (!s) return '';
  if (!/^https?:\/\//i.test(s)) s = `http://${s}`;
  s = s.replace(/\/+$/, '').replace(/\/api$/, '');
  // Bare IP or host without a port: the launcher's API listens on 8000.
  try {
    const u = new URL(s);
    if (!u.port && u.protocol === 'http:' && /^(\d+\.){3}\d+$/.test(u.hostname)) u.port = '8000';
    return u.toString().replace(/\/+$/, '');
  } catch {
    return s;
  }
}

export function getServer(): string {
  try {
    return localStorage.getItem(SERVER_KEY) || (import.meta.env.VITE_DEFAULT_SERVER as string | undefined) || '';
  } catch {
    return '';
  }
}

export function setServer(url: string): void {
  const v = normaliseServer(url);
  if (v) localStorage.setItem(SERVER_KEY, v);
  else localStorage.removeItem(SERVER_KEY);
  window.dispatchEvent(new CustomEvent('fudge-server-changed', { detail: v }));
}

/** Base URL for API calls. */
export function apiBase(): string {
  if (isNative()) {
    const s = getServer();
    return s ? `${s}/api` : '';
  }
  return ((import.meta.env.VITE_API_BASE_URL as string | undefined) || '/api').replace(/\/$/, '');
}

export const needsServer = (): boolean => isNative() && !getServer();
