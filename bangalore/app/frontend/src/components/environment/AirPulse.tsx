import { useMemo } from 'react';
import { Wind, Thermometer, Droplets } from 'lucide-react';
import { PlumeResponse } from '../../api/client';
import { pm25Band } from '../../lib/airQuality';

/** City-wide PM2.5 right now, with weather and the worst monitor. */
export function AirPulse({ plume }: { plume: PlumeResponse | null }) {
  const stats = useMemo(() => {
    if (!plume) return null;
    const ground = plume.stations.filter(s => s.kind === 'ground');
    const pts = ground.length ? ground : plume.stations;
    if (!pts.length) return null;
    const worst = pts.reduce((a, b) => (b.pm25 > a.pm25 ? b : a));
    const best = pts.reduce((a, b) => (b.pm25 < a.pm25 ? b : a));
    return { mean: plume.data.city_pm25 ?? pts.reduce((s, p) => s + p.pm25, 0) / pts.length, worst, best, n: pts.length, ground: ground.length > 0 };
  }, [plume]);

  if (!plume || !stats) {
    return (
      <div className="card" style={{ padding: 16 }}>
        <div className="uppercase-label">Bengaluru air now</div>
        <div style={{ marginTop: 8, fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>Loading the latest readings…</div>
      </div>
    );
  }
  const band = pm25Band(stats.mean);
  const w = plume.data.weather;
  return (
    <div className="card" style={{ padding: 18, display: 'flex', flexDirection: 'column', gap: 12 }}>
      <div className="uppercase-label">Bengaluru air now</div>
      <div style={{ display: 'flex', alignItems: 'baseline', gap: 10 }}>
        <span style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-4xl)', lineHeight: 1, fontVariantNumeric: 'tabular-nums' }}>{stats.mean.toFixed(0)}</span>
        <span style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>µg/m³ PM2.5<br />mean of {stats.n} {stats.ground ? 'monitors' : 'model points'}</span>
        <span className="pill" style={{ marginLeft: 'auto', background: band.color, color: '#fff', borderColor: band.color }}>{band.label}</span>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8, fontSize: 'var(--text-sm)' }}>
        <div><div style={{ color: 'var(--text-muted)', fontSize: 'var(--text-xs)' }}>Highest</div><b>{stats.worst.pm25.toFixed(0)}</b> · {stats.worst.name.replace(/, Bengaluru.*$/, '')}</div>
        <div><div style={{ color: 'var(--text-muted)', fontSize: 'var(--text-xs)' }}>Lowest</div><b>{stats.best.pm25.toFixed(0)}</b> · {stats.best.name.replace(/, Bengaluru.*$/, '')}</div>
      </div>
      {w && (
        <div style={{ display: 'flex', gap: 14, fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', borderTop: '1px solid var(--border-subtle)', paddingTop: 10 }}>
          <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}><Wind size={14} /> {w.wind_speed_10m?.toFixed(1) ?? '–'} m/s from {w.wind_direction_10m?.toFixed(0) ?? '–'}°</span>
          <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}><Thermometer size={14} /> {w.temperature_2m?.toFixed(0) ?? '–'}°C</span>
          <span style={{ display: 'flex', alignItems: 'center', gap: 4 }}><Droplets size={14} /> {w.relative_humidity_2m?.toFixed(0) ?? '–'}%</span>
        </div>
      )}
    </div>
  );
}
