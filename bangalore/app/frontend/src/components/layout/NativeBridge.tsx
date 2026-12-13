import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { App } from '@capacitor/app';
import { SplashScreen } from '@capacitor/splash-screen';
import { StatusBar, Style } from '@capacitor/status-bar';
import { isNative, needsServer } from '../../lib/platform';
import { listenForStravaRedirect } from '../../lib/strava';

/** Android-only glue: status bar, back button, Strava sign-in return, first-run server setup. */
export function NativeBridge() {
  const navigate = useNavigate();
  const location = useLocation();
  const [toast, setToast] = useState<{ ok: boolean; text: string } | null>(null);

  useEffect(() => {
    if (!isNative()) return;
    StatusBar.setStyle({ style: Style.Light }).catch(() => {});
    StatusBar.setBackgroundColor({ color: '#F6F2E8' }).catch(() => {});
    SplashScreen.hide().catch(() => {});
    listenForStravaRedirect((ok, text) => {
      setToast({ ok, text });
      window.dispatchEvent(new CustomEvent('fudge-strava-changed'));
      navigate('/settings');
      window.setTimeout(() => setToast(null), 6000);
    });
    const back = App.addListener('backButton', ({ canGoBack }) => {
      if (canGoBack && window.location.pathname !== '/') window.history.back();
      else App.minimizeApp();
    });
    if (needsServer()) navigate('/settings', { replace: true });
    return () => { back.then(h => h.remove()).catch(() => {}); };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // On the phone, opening the app lands on Navigate rather than the marketing page.
  useEffect(() => {
    if (isNative() && location.pathname === '/' && !needsServer()) navigate('/go', { replace: true });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (!toast) return null;
  return (
    <div className="nav-toast" style={{ position: 'fixed', top: 'calc(70px + env(safe-area-inset-top, 0px))', background: toast.ok ? 'var(--route-safe)' : 'var(--high-risk)', zIndex: 2000 }}>
      {toast.text}
    </div>
  );
}
