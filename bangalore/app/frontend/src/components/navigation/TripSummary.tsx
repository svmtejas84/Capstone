import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, CheckCircle2, ExternalLink, HeartPulse, Loader2 } from 'lucide-react';
import { getStravaStatus, getStravaUpload, postStravaUpload, postTrackExposure, StravaStatus, TrackExposure } from '../../api/client';
import { NavState } from '../../runtime/NavigationSession';
import { formatDistance } from '../../lib/navigation';
import { pm25Band } from '../../lib/airQuality';
import { healthStatus, HealthStatus, requestHealthPermissions, saveTripToHealth } from '../../lib/health';
import { isNative } from '../../lib/platform';
import { MODE_LABEL } from '../routing/ModeSelector';
import { saveTrip } from '../../lib/trips';

type Job = { state: 'idle' | 'busy' | 'done' | 'error'; text?: string; url?: string };

/** End of a trip: what you breathed, and where to send it. */
export function TripSummary({ nav, onDone }: { nav: NavState; onDone: () => void }) {
  const [exposure, setExposure] = useState<TrackExposure | null>(null);
  const [strava, setStrava] = useState<StravaStatus | null>(null);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [hJob, setHJob] = useState<Job>({ state: 'idle' });
  const [sJob, setSJob] = useState<Job>({ state: 'idle' });

  const start = nav.startedAt ?? Date.now();
  const end = nav.endedAt ?? Date.now();
  const durationS = Math.max(1, (end - start) / 1000);
  const name = `${MODE_LABEL[nav.mode]} to ${nav.destination?.name.split(',')[0] ?? 'destination'}`;

  useEffect(() => {
    if (nav.track.length >= 2) postTrackExposure(nav.mode, nav.track).then(setExposure).catch(() => setExposure(null));
    getStravaStatus().then(setStrava).catch(() => setStrava(null));
    healthStatus().then(setHealth);
  }, [nav.track, nav.mode]);

  const dose = exposure?.dose_ug ?? nav.doseSoFar;
  const distance = exposure?.distance_m ?? (nav.geometry?.length ?? 0) - nav.remainingM;
  const mean = exposure?.mean_concentration_ug_m3 ?? null;
  const band = mean != null ? pm25Band(mean) : null;
  const description = `Fudge Routing: ${dose.toFixed(1)} µg PM2.5 inhaled${mean != null ? `, average ${Math.round(mean)} µg/m³` : ''}. Route: ${nav.candidate?.label ?? 'planned'}${nav.reroutes ? `, ${nav.reroutes} reroutes` : ''}${nav.cleanerSwitches ? `, ${nav.cleanerSwitches} switches to cleaner air` : ''}.`;

  useEffect(() => {
    if (nav.track.length >= 2) saveTrip({ name, mode: nav.mode, start, end, distance_m: distance, dose_ug: dose, mean_pm25: mean, simulated: nav.simulated });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [exposure]);

  const toHealth = async () => {
    setHJob({ state: 'busy' });
    try {
      let st = health ?? await healthStatus();
      if (st.healthConnect !== 'available') throw new Error('Health Connect is not available. Open Settings > Samsung Health to set it up.');
      if (!st.allGranted) {
        const r = await requestHealthPermissions();
        st = { ...st, ...r };
        setHealth(st);
        if (!r.allGranted) throw new Error('Allow Fudge Routing in Health Connect to save trips.');
      }
      const res = await saveTripToHealth({ title: name, notes: description, mode: nav.mode, startMs: start, endMs: end, distance_m: distance, points: nav.track });
      setHJob({ state: 'done', text: `Saved with ${res.routePoints} GPS points. It shows in Samsung Health after its next Health Connect sync.` });
    } catch (e) {
      setHJob({ state: 'error', text: e instanceof Error ? e.message : 'Could not save.' });
    }
  };

  const toStrava = async () => {
    setSJob({ state: 'busy' });
    try {
      const up = await postStravaUpload({ name, description, mode: nav.mode, points: nav.track });
      let res = up;
      for (let i = 0; i < 8 && !res.activity_id && !res.error; i++) {
        await new Promise(r => setTimeout(r, 2000));
        res = await getStravaUpload(up.upload_id, up.sport_type);
      }
      if (res.error) throw new Error(res.error);
      setSJob({ state: 'done', text: res.activity_id ? 'Uploaded to Strava.' : 'Uploaded; Strava is still processing it.', url: res.url });
    } catch (e) {
      setSJob({ state: 'error', text: e instanceof Error ? e.message : 'Upload failed.' });
    }
  };

  const stravaOk = strava?.connected && (nav.mode === 'jogger' || nav.mode === 'cyclist');

  return (
    <div className="side-panel go-setup">
      <div className="card" style={{ padding: 16, display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <CheckCircle2 size={20} color="var(--route-safe)" />
          <h2 style={{ fontSize: 'var(--text-xl)' }}>{nav.remainingM < 40 ? 'You have arrived' : 'Trip ended'}</h2>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 8 }}>
          <Box label="Distance" value={formatDistance(distance)} />
          <Box label="Time" value={`${Math.round(durationS / 60)} min`} />
          <Box label="PM2.5 inhaled" value={`${dose.toFixed(1)} µg`} sub={`plan was ${nav.plannedDose.toFixed(1)} µg`} />
          <Box label="Average air" value={mean != null ? `${Math.round(mean)} µg/m³` : '…'} sub={band?.label} color={band?.color} />
        </div>
        {(nav.reroutes > 0 || nav.cleanerSwitches > 0) && (
          <div style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>
            {nav.reroutes} reroute{nav.reroutes === 1 ? '' : 's'} after leaving the route, {nav.cleanerSwitches} switch{nav.cleanerSwitches === 1 ? '' : 'es'} to cleaner air.
          </div>
        )}
        {nav.simulated && <div className="pill" style={{ alignSelf: 'flex-start' }}>Simulated trip</div>}

        {isNative() && (
          <Action icon={<HeartPulse size={16} />} label="Save to Samsung Health" job={hJob} onClick={toHealth} disabled={nav.track.length < 2} />
        )}
        {stravaOk ? (
          <Action icon={<Activity size={16} />} label="Upload to Strava" job={sJob} onClick={toStrava} disabled={nav.track.length < 2} />
        ) : (
          <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
            {strava?.connected ? 'Strava takes walks, runs and rides only.' : <>Connect Strava in <Link to="/settings" style={{ color: 'var(--accent)' }}>Settings</Link> to upload trips.</>}
          </div>
        )}
        <button className="btn-primary" onClick={onDone}>Done</button>
      </div>
    </div>
  );
}

function Box({ label, value, sub, color }: { label: string; value: string; sub?: string; color?: string }) {
  return (
    <div style={{ padding: '10px 12px', borderRadius: 12, background: 'var(--surface-deep)' }}>
      <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{label}</div>
      <div style={{ fontSize: 'var(--text-lg)', fontWeight: 700, color }}>{value}</div>
      {sub && <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{sub}</div>}
    </div>
  );
}

function Action({ icon, label, job, onClick, disabled }: { icon: React.ReactNode; label: string; job: Job; onClick: () => void; disabled?: boolean }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
      <button className="btn-ghost" disabled={disabled || job.state === 'busy' || job.state === 'done'} onClick={onClick}
        style={{ display: 'flex', gap: 8, alignItems: 'center', justifyContent: 'center' }}>
        {job.state === 'busy' ? <Loader2 size={16} className="spin" /> : job.state === 'done' ? <CheckCircle2 size={16} color="var(--route-safe)" /> : icon}
        {label}
      </button>
      {job.text && (
        <span style={{ fontSize: 'var(--text-xs)', color: job.state === 'error' ? 'var(--high-risk)' : 'var(--text-secondary)' }}>
          {job.text} {job.url && <a href={job.url} target="_blank" rel="noreferrer" style={{ color: 'var(--accent)', display: 'inline-flex', gap: 3, alignItems: 'center' }}>Open <ExternalLink size={11} /></a>}
        </span>
      )}
    </div>
  );
}
