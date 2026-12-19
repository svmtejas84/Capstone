import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Activity, CheckCircle2, CircleAlert, HeartPulse, Loader2, Server, Smartphone, UserRound, Wind } from 'lucide-react';
import {
  getHealth, getMeta, getStravaActivities, getStravaActivityExposure, getStravaStatus, postStravaDisconnect,
  StravaActivity, StravaStatus, TrackExposure, getAuthConfig, postGoogleSignIn, deleteMe, getServerTrips, getMe, ServerTrip,
} from '../api/client';
import { authSnapshot, loadGis, nativeGoogleIdToken, setSession, signOutEverywhere, subscribeAuth } from '../lib/auth';
import { getServer, isNative, normaliseServer, setServer } from '../lib/platform';
import { connectStrava } from '../lib/strava';
import { healthStatus, HealthStatus, openHealthConnect, openSamsungHealth, requestHealthPermissions } from '../lib/health';
import { loadTrips } from '../lib/trips';
import { pm25Band } from '../lib/airQuality';
import { formatDistance } from '../lib/navigation';
import { ExposureStrip } from '../components/routing/ExposureStrip';
import { MODE_LABEL } from '../components/routing/ModeSelector';

function Section({ icon, title, children }: { icon: React.ReactNode; title: string; children: React.ReactNode }) {
  return (
    <section className="card" style={{ padding: 18, display: 'flex', flexDirection: 'column', gap: 12 }}>
      <h2 style={{ fontSize: 'var(--text-lg)', display: 'flex', alignItems: 'center', gap: 8 }}>{icon}{title}</h2>
      {children}
    </section>
  );
}

function Note({ ok, children }: { ok?: boolean; children: React.ReactNode }) {
  return (
    <div style={{ display: 'flex', gap: 8, fontSize: 'var(--text-sm)', color: ok ? 'var(--route-safe)' : 'var(--text-secondary)', alignItems: 'flex-start' }}>
      {ok ? <CheckCircle2 size={16} style={{ flexShrink: 0, marginTop: 2 }} /> : <CircleAlert size={16} style={{ flexShrink: 0, marginTop: 2, color: 'var(--caution)' }} />}
      <span>{children}</span>
    </div>
  );
}

export function SettingsPage() {
  return (
    <div className="page-narrow">
      <h1 style={{ fontSize: 'var(--text-3xl)' }}>Settings</h1>
      <AccountSection />
      <ServerSection />
      <SamsungHealthSection />
      <StravaSection />
      <TripsSection />
      <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
        Fudge Routing · Bengaluru · <Link to="/privacy" style={{ color: 'var(--accent)' }}>Privacy and health data</Link>
      </p>
    </div>
  );
}

/* ── Account (Sign in with Google) ── */

function GoogleG() {
  return (
    <svg width="18" height="18" viewBox="0 0 48 48" aria-hidden>
      <path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9 3.6l6.7-6.7C35.6 2.4 30.2 0 24 0 14.6 0 6.6 5.4 2.6 13.2l7.8 6.1C12.3 13.6 17.7 9.5 24 9.5z" />
      <path fill="#4285F4" d="M46.1 24.6c0-1.6-.1-3.1-.4-4.6H24v9h12.4c-.5 2.9-2.2 5.3-4.6 6.9l7.4 5.7c4.3-4 6.9-9.9 6.9-17z" />
      <path fill="#FBBC05" d="M10.4 28.7c-.5-1.4-.8-3-.8-4.7s.3-3.2.8-4.7l-7.8-6.1C1 16.5 0 20.1 0 24s1 7.5 2.6 10.8l7.8-6.1z" />
      <path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.4-5.7c-2.1 1.4-4.8 2.3-8.5 2.3-6.3 0-11.7-4.1-13.6-9.8l-7.8 6.1C6.6 42.6 14.6 48 24 48z" />
    </svg>
  );
}

function AccountSection() {
  const auth = useSyncExternalStore(subscribeAuth, authSnapshot);
  const [cfg, setCfg] = useState<{ google_client_id: string | null; enabled: boolean } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [trips, setTrips] = useState<ServerTrip[] | null>(null);
  const btnRef = useRef<HTMLDivElement>(null);

  const finish = useCallback(async (idToken: string) => {
    setBusy(true); setError(null);
    try {
      const r = await postGoogleSignIn(idToken);
      setSession(r.token, r.user);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Sign-in failed.');
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => { getAuthConfig().then(setCfg).catch(() => setCfg(null)); }, []);

  // Web: render Google's own button.
  useEffect(() => {
    if (isNative() || auth.token || !cfg?.enabled || !cfg.google_client_id || !btnRef.current) return;
    let cancelled = false;
    loadGis().then(g => {
      if (cancelled || !btnRef.current) return;
      g.accounts.id.initialize({ client_id: cfg.google_client_id!, callback: r => void finish(r.credential) });
      g.accounts.id.renderButton(btnRef.current, { theme: 'outline', size: 'large', shape: 'pill', text: 'signin_with', width: 280 });
    }).catch(e => setError(`${e.message}. Check your internet connection.`));
    return () => { cancelled = true; };
  }, [cfg, auth.token, finish]);

  // Signed in: refresh the profile and load the account's trips.
  useEffect(() => {
    if (!auth.token) { setTrips(null); return; }
    getMe().then(u => setSession(auth.token!, u)).catch(() => {});
    getServerTrips().then(r => setTrips(r.trips)).catch(() => setTrips(null));
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [auth.token]);

  return (
    <Section icon={<UserRound size={18} color="var(--accent)" />} title="Account">
      {auth.user ? (
        <>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            {auth.user.picture
              ? <img src={auth.user.picture} alt="" referrerPolicy="no-referrer" style={{ width: 40, height: 40, borderRadius: 999 }} />
              : <span style={{ width: 40, height: 40, borderRadius: 999, background: 'var(--accent-dim)', display: 'grid', placeItems: 'center', fontWeight: 700 }}>{(auth.user.name ?? '?')[0]}</span>}
            <div style={{ display: 'flex', flexDirection: 'column' }}>
              <b>{auth.user.name}</b>
              <span style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>{auth.user.email}</span>
            </div>
          </div>
          <Note ok>Signed in with Google. Your trips are saved to your account{trips ? ` (${trips.length} so far)` : ''}, so they follow you between the phone and the web app.</Note>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <button className="btn-ghost" onClick={() => void signOutEverywhere()}>Sign out</button>
            <button className="btn-ghost" style={{ color: 'var(--high-risk)' }} onClick={async () => {
              if (!window.confirm('Delete your Fudge Routing account and its saved trips from the server?')) return;
              await deleteMe().catch(() => {});
              await signOutEverywhere();
            }}>Delete account</button>
          </div>
        </>
      ) : cfg && !cfg.enabled ? (
        <Note>
          Google sign-in is not set up on the server yet: add <code className="mono">GOOGLE_OAUTH_CLIENT_ID</code> to <code className="mono">bangalore/.env</code> and restart.
          Everything else works without an account.
        </Note>
      ) : (
        <>
          <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>Sign in to keep your trips and exposure history in one place across the phone and the web app.</p>
          {isNative() ? (
            <button className="btn-ghost" disabled={busy || !cfg?.google_client_id} onClick={async () => {
              setError(null);
              try { await finish(await nativeGoogleIdToken(cfg!.google_client_id!)); }
              catch (e) { const m = e instanceof Error ? e.message : 'Sign-in failed.'; if (!/cancel/i.test(m)) setError(m); }
            }} style={{ display: 'flex', gap: 10, alignItems: 'center', justifyContent: 'center', padding: '10px 16px', alignSelf: 'flex-start' }}>
              {busy ? <Loader2 size={18} className="spin" /> : <GoogleG />} Sign in with Google
            </button>
          ) : (
            <div ref={btnRef} style={{ minHeight: 44 }}>{busy && <Loader2 size={18} className="spin" />}</div>
          )}
        </>
      )}
      {error && <Note>{error}</Note>}
    </Section>
  );
}

/* ── Server ── */

function ServerSection() {
  const native = isNative();
  const [value, setValue] = useState(getServer());
  const [check, setCheck] = useState<{ state: 'idle' | 'busy' | 'ok' | 'error'; text?: string }>({ state: 'idle' });

  const test = useCallback(async () => {
    setCheck({ state: 'busy' });
    try {
      const h = await getHealth();
      const m = await getMeta().catch(() => null);
      const search = m?.place_search === 'google' ? 'Place search: Google Maps.' : 'Place search: built-in list + OpenStreetMap (add GOOGLE_MAPS_API_KEY to bangalore/.env for Google Maps).';
      setCheck({ state: 'ok', text: `Connected: ${h.city}, ${h.road_arcs.toLocaleString('en-IN')} road segments, air data ${h.data_mode}. ${search}` });
    } catch (e) {
      setCheck({ state: 'error', text: e instanceof Error ? e.message : 'Not reachable.' });
    }
  }, []);

  useEffect(() => { if (!native || getServer()) void test(); }, [native, test]);

  return (
    <Section icon={<Server size={18} color="var(--accent)" />} title="Server">
      {native ? (
        <>
          <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', lineHeight: 1.55 }}>
            The app gets routes and air data from your Fudge Routing backend. On your laptop run <code className="mono">./start.sh --lan</code>,
            keep the phone on the same Wi-Fi, and enter the address it prints (for example <code className="mono">192.168.1.20:8000</code>).
          </p>
          <div style={{ display: 'flex', gap: 8 }}>
            <input className="input" value={value} onChange={e => setValue(e.target.value)} placeholder="192.168.1.20:8000"
              inputMode="url" autoCapitalize="off" autoCorrect="off" style={{ flex: 1 }} aria-label="Server address" />
            <button className="btn-primary" onClick={() => { setServer(value); setValue(normaliseServer(value)); void test(); }}>Save</button>
          </div>
        </>
      ) : (
        <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>This browser uses the backend started by <code className="mono">./start.sh</code> on this computer.</p>
      )}
      {check.state === 'busy' && <Note><Loader2 size={14} className="spin" /> Checking…</Note>}
      {check.state === 'ok' && <Note ok>{check.text}</Note>}
      {check.state === 'error' && <Note>{check.text}</Note>}
    </Section>
  );
}

/* ── Samsung Health (Health Connect) ── */

function SamsungHealthSection() {
  const native = isNative();
  const [st, setSt] = useState<HealthStatus | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const refresh = useCallback(() => { healthStatus().then(setSt); }, []);
  useEffect(() => {
    refresh();
    const onVisible = () => { if (document.visibilityState === 'visible') refresh(); };
    document.addEventListener('visibilitychange', onVisible);
    return () => document.removeEventListener('visibilitychange', onVisible);
  }, [refresh]);

  return (
    <Section icon={<HeartPulse size={18} color="var(--high-risk)" />} title="Samsung Health">
      {!native ? (
        <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>
          Available in the Android app. Trips are saved to Samsung Health as workouts with their GPS route, and heart rate from a Galaxy Watch shows while you navigate.
        </p>
      ) : !st ? <Note><Loader2 size={14} className="spin" /> Checking…</Note> : (
        <>
          <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', lineHeight: 1.55 }}>
            Samsung Health shares data with other apps through Health Connect. Fudge Routing writes each trip as a workout with its route and distance,
            and reads heart rate (for example from a Galaxy Watch) during a trip. In Samsung Health, turn on <b>Settings &gt; Health Connect</b> sync.
          </p>
          {st.healthConnect === 'available' ? <Note ok>Health Connect is ready{st.model ? ` on this ${st.manufacturer} ${st.model}` : ''}.</Note>
            : st.healthConnect === 'update_required' ? <Note>Health Connect needs an update from the Play Store.</Note>
              : <Note>Health Connect is not installed. Install "Health Connect by Android" from the Play Store (built in from Android 14).</Note>}
          {st.samsungHealthInstalled ? <Note ok>Samsung Health is installed.</Note> : <Note>Samsung Health is not installed on this phone.</Note>}
          {st.allGranted ? <Note ok>Fudge Routing may save trips and read heart rate.</Note> : <Note>Fudge Routing has not been allowed yet.</Note>}
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            {!st.allGranted && st.healthConnect === 'available' && (
              <button className="btn-primary" onClick={async () => {
                try { const r = await requestHealthPermissions(); setMsg(r.allGranted ? 'Access granted.' : 'Some permissions were not granted.'); } catch (e) { setMsg(e instanceof Error ? e.message : 'Failed.'); }
                refresh();
              }}>Allow access</button>
            )}
            <button className="btn-ghost" onClick={() => openHealthConnect().catch(e => setMsg(e.message))}>Open Health Connect</button>
            <button className="btn-ghost" onClick={() => openSamsungHealth().catch(e => setMsg(e.message))}>Open Samsung Health</button>
          </div>
          {msg && <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>{msg}</span>}
        </>
      )}
    </Section>
  );
}

/* ── Strava ── */

function StravaSection() {
  const [params, setParams] = useSearchParams();
  const [status, setStatus] = useState<StravaStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [acts, setActs] = useState<StravaActivity[] | null>(null);
  const [exp, setExp] = useState<Record<number, TrackExposure | string>>({});

  const load = useCallback(async () => {
    try {
      const s = await getStravaStatus();
      setStatus(s);
      setError(null);
      if (s.connected) setActs((await getStravaActivities()).activities);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not reach the server.');
    }
  }, []);

  useEffect(() => {
    void load();
    const onDone = () => void load();
    window.addEventListener('fudge-strava-changed', onDone);
    return () => window.removeEventListener('fudge-strava-changed', onDone);
  }, [load]);

  const flag = params.get('strava');
  useEffect(() => {
    if (!flag) return;
    if (flag === 'error') setError(`Strava sign-in did not finish (${params.get('reason') ?? 'unknown reason'}).`);
    void load();
    params.delete('strava'); params.delete('reason');
    setParams(params, { replace: true });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [flag]);

  const analyse = async (id: number) => {
    setExp(e => ({ ...e, [id]: 'loading' }));
    try {
      const r = await getStravaActivityExposure(id);
      setExp(e => ({ ...e, [id]: r.exposure }));
    } catch (err) {
      setExp(e => ({ ...e, [id]: err instanceof Error ? err.message : 'Failed' }));
    }
  };

  return (
    <Section icon={<Activity size={18} color="#E2541C" />} title="Strava">
      {status && !status.configured && (
        <Note>
          The server has no Strava app yet. Create one at strava.com/settings/api with Authorization Callback Domain <code className="mono">fudgerouting</code>,
          then add <code className="mono">STRAVA_CLIENT_ID</code> and <code className="mono">STRAVA_CLIENT_SECRET</code> to <code className="mono">bangalore/.env</code> and restart.
        </Note>
      )}
      {status?.configured && !status.connected && (
        <>
          <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>Upload walks and rides from Fudge Routing, and see how much PM2.5 you breathed on your recent Strava activities.</p>
          <button className="btn-primary" disabled={busy} style={{ background: '#E2541C', borderColor: '#E2541C' }} onClick={async () => {
            setBusy(true);
            try { await connectStrava(); } catch (e) { setError(e instanceof Error ? e.message : 'Could not start Strava sign-in.'); } finally { setBusy(false); }
          }}>Connect with Strava</button>
        </>
      )}
      {status?.connected && (
        <>
          <Note ok>Connected{status.athlete?.name ? ` as ${status.athlete.name}` : ''}. Finished walks and rides can be uploaded from the trip summary.</Note>
          {acts && acts.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              <b style={{ fontSize: 'var(--text-sm)' }}>Recent activities</b>
              {acts.map(a => {
                const e = exp[a.id];
                const band = typeof e === 'object' ? pm25Band(e.mean_concentration_ug_m3) : null;
                return (
                  <div key={a.id} style={{ padding: 10, borderRadius: 12, border: '1px solid var(--border-subtle)', display: 'flex', flexDirection: 'column', gap: 6 }}>
                    <div style={{ display: 'flex', gap: 8, alignItems: 'baseline' }}>
                      <a href={a.url} target="_blank" rel="noreferrer" style={{ fontWeight: 600 }}>{a.name}</a>
                      <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>{a.sport_type} · {formatDistance(a.distance_m)}</span>
                      {a.has_map && e === undefined && <button className="btn-ghost" style={{ marginLeft: 'auto', padding: '4px 10px', fontSize: 'var(--text-xs)' }} onClick={() => analyse(a.id)}>Air on this</button>}
                    </div>
                    {e === 'loading' && <Note><Loader2 size={14} className="spin" /> Matching the track to Bengaluru roads…</Note>}
                    {typeof e === 'string' && e !== 'loading' && <Note>{e}</Note>}
                    {typeof e === 'object' && (
                      <>
                        <div style={{ fontSize: 'var(--text-sm)' }}>
                          <b>{e.dose_ug.toFixed(1)} µg</b> PM2.5 inhaled · average <b style={{ color: band?.color }}>{Math.round(e.mean_concentration_ug_m3)} µg/m³</b> ({band?.label}) · peak {Math.round(e.max_concentration_ug_m3)}
                          {e.matched_share < 0.5 && <span style={{ color: 'var(--text-muted)' }}> · mostly off Bengaluru roads, background air used</span>}
                        </div>
                        <ExposureStrip values={e.segments.map(s => s[2])} />
                      </>
                    )}
                  </div>
                );
              })}
            </div>
          )}
          <button className="btn-ghost" onClick={async () => { await postStravaDisconnect().catch(() => {}); setActs(null); setExp({}); void load(); }}>Disconnect Strava</button>
        </>
      )}
      {error && <Note>{error}</Note>}
    </Section>
  );
}

/* ── Trips on this device ── */

function TripsSection() {
  const trips = loadTrips();
  return (
    <Section icon={<Wind size={18} color="var(--atmo-cyan)" />} title="Your trips">
      {trips.length === 0 ? (
        <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>
          No trips yet. Start one from <Link to="/go" style={{ color: 'var(--accent)' }}>Navigate</Link>.
        </p>
      ) : trips.map(t => {
        const band = t.mean_pm25 != null ? pm25Band(t.mean_pm25) : null;
        return (
          <div key={t.start} style={{ display: 'flex', gap: 10, alignItems: 'center', fontSize: 'var(--text-sm)' }}>
            <Smartphone size={14} color="var(--text-muted)" />
            <span style={{ flex: 1 }}>{t.name}{t.simulated ? ' (simulated)' : ''}<br />
              <span style={{ color: 'var(--text-muted)', fontSize: 'var(--text-xs)' }}>
                {new Date(t.start).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata', dateStyle: 'medium', timeStyle: 'short' })} · {MODE_LABEL[t.mode]} · {formatDistance(t.distance_m)}
              </span>
            </span>
            <span style={{ textAlign: 'right' }}><b>{t.dose_ug.toFixed(1)} µg</b><br />
              {band && <span style={{ color: band.color, fontSize: 'var(--text-xs)' }}>{Math.round(t.mean_pm25!)} µg/m³</span>}
            </span>
          </div>
        );
      })}
    </Section>
  );
}
