import { AlertTriangle } from 'lucide-react';
import { PlumeResponse, WakeFeature } from '../../api/client';

export function WakeAlert({ plume }: { plume: PlumeResponse | null }) {
  const wake = plume?.wake as WakeFeature | null | undefined;
  if (!wake || wake.type !== 'Feature' || !wake.geometry) return null;
  const p = wake.properties ?? {};
  return (
    <div className="card" style={{ padding: 14, display: 'flex', gap: 10, alignItems: 'flex-start' }}>
      <AlertTriangle color="var(--high-risk)" size={18} style={{ flexShrink: 0, marginTop: 2 }} />
      <div style={{ fontSize: 'var(--text-sm)', lineHeight: 1.45 }}>
        <div style={{ fontWeight: 600 }}>{p.label ?? 'Downwind zone'}</div>
        <div style={{ color: 'var(--text-secondary)' }}>
          Air from a {p.source_pm25?.toFixed(0)} µg/m³ monitor drifts about {((p.reach_m ?? 0) / 1000).toFixed(1)} km toward {p.bearing_deg?.toFixed(0)}° over the next {p.horizon_minutes} min at the current wind ({p.wind_speed_ms?.toFixed(1)} m/s).
        </div>
      </div>
    </div>
  );
}
