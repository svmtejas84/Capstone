import { PM25_BANDS } from '../../lib/airQuality';

export function PollutionLegend() {
  const ranges = ['0–30', '31–60', '61–90', '91–120', '121–250', '250+'];
  return (
    <div className="card" style={{ padding: 14, display: 'flex', flexDirection: 'column', gap: 6 }}>
      <div className="uppercase-label">PM2.5 categories (CPCB)</div>
      {PM25_BANDS.map((b, i) => (
        <div key={b.label} style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 'var(--text-sm)' }}>
          <span style={{ width: 22, height: 6, borderRadius: 3, background: b.color }} />
          <span style={{ width: 92 }}>{b.label}</span>
          <span style={{ color: 'var(--text-muted)' }}>{ranges[i]} µg/m³</span>
        </div>
      ))}
    </div>
  );
}
