/* ============================================================
   STRAVA sign-in. The client secret lives on the backend; the app only
   opens Strava's page and hands the one-time code back.
   - Web: Strava redirects to /api/integrations/strava/callback (proxied to
     the backend), which stores the tokens and returns to /settings.
   - Android: Strava redirects to fudgerouting://fudgerouting/strava, which
     reopens the app; App.addListener('appUrlOpen') posts the code.
   ============================================================ */
import { App } from '@capacitor/app';
import { Browser } from '@capacitor/browser';
import { getStravaAuthorizeUrl, postStravaExchange } from '../api/client';
import { isNative } from './platform';

export const MOBILE_REDIRECT = 'fudgerouting://fudgerouting/strava';

export async function connectStrava(): Promise<void> {
  if (isNative()) {
    const { url } = await getStravaAuthorizeUrl(MOBILE_REDIRECT, true);
    await Browser.open({ url, presentationStyle: 'popover' });
  } else {
    const { url } = await getStravaAuthorizeUrl(`${window.location.origin}/api/integrations/strava/callback`, false);
    window.location.href = url;
  }
}

/** Android: finish the sign-in when Strava sends the user back to the app. */
export function listenForStravaRedirect(onDone: (ok: boolean, message: string) => void): void {
  if (!isNative()) return;
  App.addListener('appUrlOpen', async ({ url }) => {
    if (!url.startsWith('fudgerouting://')) return;
    const u = new URL(url.replace('fudgerouting://', 'https://'));
    if (!u.pathname.startsWith('/strava')) return;
    Browser.close().catch(() => {});
    const code = u.searchParams.get('code');
    if (!code) {
      onDone(false, u.searchParams.get('error') === 'access_denied' ? 'Strava access was declined.' : 'Strava did not return a sign-in code.');
      return;
    }
    try {
      const status = await postStravaExchange(code, u.searchParams.get('scope'));
      onDone(true, `Connected to Strava${status.athlete?.name ? ` as ${status.athlete.name}` : ''}.`);
    } catch (e) {
      onDone(false, e instanceof Error ? e.message : 'Strava sign-in failed.');
    }
  });
}
