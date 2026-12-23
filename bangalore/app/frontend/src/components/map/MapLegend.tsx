import { PM25_BANDS } from '../../lib/airQuality';

/** PM2.5 scale used on roads, routes and stations (CPCB categories). */
export function MapLegend({ title = 'PM2.5 on the road (µg/m³)' }: { title?: string }) {
  const edges = ['0', '30', '60', '90', '120', '250'];
  return (
    <div className="card" style={{ position: 'absolute', right: 16, bottom: 28, padding: '8px 12px', fontSize: 11, color: 'var(--text-secondary)', zIndex: 5 }}>
      <div style={{ fontWeight: 600, marginBottom: 6, color: 'var(--text-primary)' }}>{title}</div>
      <div style={{ display: 'flex', gap: 2 }}>
        {PM25_BANDS.map(b => (
          <div key={b.label} title={b.label} style={{ width: 34 }}>
            <div style={{ height: 6, background: b.color, borderRadius: 3 }} />
          </div>
        ))}
      </div>
      <div style={{ display: 'flex', gap: 2 }}>
        {edges.map(e => <div key={e} style={{ width: 34 }}>{e}</div>)}
      </div>
    </div>
  );
}
