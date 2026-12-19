/* ============================================================
   ACCOUNT — "Sign in with Google".
   Web: Google Identity Services button (accounts.google.com/gsi/client).
   Android: native Credential Manager (FudgeAuthPlugin.kt), because Google
   does not allow its sign-in page inside an app's WebView.
   Either way the Google ID token goes to the backend (POST /auth/google),
   which checks it and returns a Fudge Routing session token.
   ============================================================ */
import { registerPlugin } from '@capacitor/core';
import { isNative } from './platform';

export interface Account { sub: string; email: string | null; name: string | null; picture: string | null; trips: number }

interface AuthState { token: string | null; user: Account | null }

interface FudgeAuthPlugin {
  signIn(opts: { serverClientId: string; nonce?: string }): Promise<{ idToken: string; email: string; name?: string; picture?: string }>;
  signOut(): Promise<void>;
}
const FudgeAuth = registerPlugin<FudgeAuthPlugin>('FudgeAuth');

const KEY = 'fudge.session';
let state: AuthState = load();
const listeners = new Set<() => void>();

function load(): AuthState {
  try {
    return JSON.parse(localStorage.getItem(KEY) || 'null') ?? { token: null, user: null };
  } catch {
    return { token: null, user: null };
  }
}

function set(next: AuthState) {
  state = next;
  if (next.token) localStorage.setItem(KEY, JSON.stringify(next));
  else localStorage.removeItem(KEY);
  listeners.forEach(l => l());
}

export const authSnapshot = () => state;
export const subscribeAuth = (l: () => void) => { listeners.add(l); return () => { listeners.delete(l); }; };
export const sessionToken = () => state.token;

/** Called by the API client when the server says the session is gone. */
export function sessionExpired() {
  if (state.token) set({ token: null, user: null });
}

export function setSession(token: string, user: Account) {
  set({ token, user });
}

/** Android: run the native Google account picker and return an ID token. */
export async function nativeGoogleIdToken(serverClientId: string): Promise<string> {
  const r = await FudgeAuth.signIn({ serverClientId });
  return r.idToken;
}

export async function signOutEverywhere() {
  set({ token: null, user: null });
  if (isNative()) await FudgeAuth.signOut().catch(() => {});
  else (window as unknown as { google?: { accounts?: { id?: { disableAutoSelect: () => void } } } }).google?.accounts?.id?.disableAutoSelect();
}

/* ── Web: Google Identity Services ── */

type Gis = { accounts: { id: {
  initialize: (o: { client_id: string; callback: (r: { credential: string }) => void; auto_select?: boolean; ux_mode?: string }) => void;
  renderButton: (el: HTMLElement, o: Record<string, unknown>) => void;
  disableAutoSelect: () => void;
} } };

let gisLoading: Promise<Gis> | null = null;

export function loadGis(): Promise<Gis> {
  const w = window as unknown as { google?: Gis };
  if (w.google?.accounts?.id) return Promise.resolve(w.google);
  if (!gisLoading) {
    gisLoading = new Promise((resolve, reject) => {
      const s = document.createElement('script');
      s.src = 'https://accounts.google.com/gsi/client';
      s.async = true;
      s.onload = () => (w.google?.accounts?.id ? resolve(w.google) : reject(new Error('Google sign-in did not load')));
      s.onerror = () => { gisLoading = null; reject(new Error('Could not reach accounts.google.com')); };
      document.head.appendChild(s);
    });
  }
  return gisLoading;
}
