import { Leaf, Zap, Scale, GitBranch } from 'lucide-react';
import { RouteCandidate } from '../../api/client';
import { formatDistance, formatTime, formatDose } from '../../lib/formatters';
import { pm25Band } from '../../lib/airQuality';
import { ExposureStrip } from './ExposureStrip';

const ICON: Record<string, React.ReactNode> = {
  'Cleanest air': <Leaf size={14} />, Fastest: <Zap size={14} />, Balanced: <Scale size={14} />, Alternative: <GitBranch size={14} />,
};

export function RouteCandidateCard({ candidate, isSelected, onSelect }: { candidate: RouteCandidate; isSelected: boolean; onSelect: () => void }) {
  const band = pm25Band(candidate.mean_concentration_ug_m3);
  const delta = candidate.dose_vs_fastest_pct;
  return (
    <button onClick={onSelect} aria-pressed={isSelected}
      style={{
        width: '100%', textAlign: 'left', padding: '12px 14px', display: 'flex', flexDirection: 'column', gap: 8,
        background: isSelected ? 'var(--surface-raised)' : 'transparent', borderRadius: 12,
        border: `1px solid ${isSelected ? 'var(--accent)' : 'var(--border-subtle)'}`,
        boxShadow: isSelected ? 'var(--shadow-sm)' : 'none',
      }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5, fontSize: 'var(--text-xs)', fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '.06em' }}>
          {ICON[candidate.label] ?? null}{candidate.label || 'Route'}
        </span>
        {candidate.recommended && <span className="pill" style={{ background: 'var(--route-safe)', color: '#fff', borderColor: 'var(--route-safe)', padding: '2px 8px' }}>Recommended</span>}
        <span style={{ marginLeft: 'auto', fontFamily: 'var(--font-display)', fontSize: 'var(--text-lg)', fontWeight: 600 }}>{formatTime(candidate.travel_time_s)}</span>
      </div>
      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>
        <span>{formatDistance(candidate.distance_m)} · <b style={{ color: band.color }}>{candidate.mean_concentration_ug_m3.toFixed(0)} µg/m³</b> avg</span>
        <span title="Inhaled PM2.5 over the trip">
          {formatDose(candidate.dose_ug)} inhaled
          {delta !== null && delta !== 0 && candidate.label !== 'Fastest' && (
            <b style={{ marginLeft: 6, color: delta < 0 ? 'var(--route-safe)' : 'var(--high-risk)' }}>{delta > 0 ? '+' : ''}{delta.toFixed(0)}%</b>
          )}
        </span>
      </div>
      <ExposureStrip values={candidate.edge_toxicities} />
    </button>
  );
}
