import { Link } from 'react-router-dom';
import { ArrowRight, Leaf, Radio, ShieldCheck, Users } from 'lucide-react';
import { useDataStatus } from '../hooks/useDataStatus';
import { DataProvenance } from '../components/data/DataFreshness';
import { pm25Band } from '../lib/airQuality';

const FEATURES = [
  { icon: <Leaf size={18} />, title: 'Cleanest, fastest, balanced', body: 'Three routes for every trip, scored by the PM2.5 you would actually inhale on foot, by bike, on a two-wheeler or in a car.' },
  { icon: <Radio size={18} />, title: 'Live monitors', body: 'CPCB/KSPCB stations through OpenAQ and WAQI, CAMS model air and live wind from Open-Meteo, refreshed every 15 minutes.' },
  { icon: <Users size={18} />, title: 'Shared-road allocation', body: 'When many people want the same clean street, a capacity-aware matching shares it fairly, walkers and cyclists first.' },
  { icon: <ShieldCheck size={18} />, title: 'Verifiable decisions', body: 'Every route is hashed with the air data it used, so anyone can check it later.' },
];

export function HomePage() {
  const { status } = useDataStatus();
  const pm = status?.city_pm25 ?? null;
  const band = pm !== null ? pm25Band(pm) : null;
  return (
    <div style={{ width: '100%' }}>
      <section style={{ padding: '72px 0 48px' }}>
        <div className="container" style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1.25fr) minmax(0, 1fr)', gap: 40, alignItems: 'center' }}>
          <div>
            <div className="uppercase-label" style={{ color: 'var(--accent)' }}>Bengaluru · toxicity-aware navigation</div>
            <h1 style={{ fontSize: 'var(--text-5xl)', margin: '12px 0 16px', lineHeight: 1.05 }}>Take the route your lungs would choose.</h1>
            <p style={{ fontSize: 'var(--text-md)', color: 'var(--text-secondary)', maxWidth: 520, lineHeight: 1.6, marginBottom: 28 }}>
              Directions across Bengaluru that weigh the air on every street, not just the minutes on the clock.
            </p>
            <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
              <Link to="/navigate" className="btn-primary" style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>Get directions <ArrowRight size={16} /></Link>
              <Link to="/environment" className="btn-ghost" style={{ padding: '12px 18px' }}>See the air right now</Link>
            </div>
          </div>
          <div className="card" style={{ padding: 22 }}>
            <div className="uppercase-label">City PM2.5 now</div>
            <div style={{ display: 'flex', alignItems: 'baseline', gap: 10, margin: '6px 0 14px' }}>
              <span style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-5xl)', lineHeight: 1 }}>{pm !== null ? pm.toFixed(0) : '—'}</span>
              <span style={{ color: 'var(--text-secondary)' }}>µg/m³</span>
              {band && <span className="pill" style={{ marginLeft: 'auto', background: band.color, color: '#fff', borderColor: band.color }}>{band.label}</span>}
            </div>
            <DataProvenance status={status} compact />
          </div>
        </div>
      </section>
      <section style={{ padding: '24px 0 72px' }}>
        <div className="container" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(230px, 1fr))', gap: 14 }}>
          {FEATURES.map(f => (
            <div key={f.title} className="card" style={{ padding: 18 }}>
              <div style={{ width: 34, height: 34, borderRadius: 10, background: 'var(--accent-dim)', color: 'var(--accent)', display: 'grid', placeItems: 'center', marginBottom: 10 }}>{f.icon}</div>
              <h3 style={{ fontSize: 'var(--text-lg)', marginBottom: 6 }}>{f.title}</h3>
              <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', lineHeight: 1.6 }}>{f.body}</p>
            </div>
          ))}
        </div>
      </section>
      <style>{`@media (max-width: 860px) { section .container[style*="grid-template-columns: minmax"] { grid-template-columns: 1fr !important; } }`}</style>
    </div>
  );
}
