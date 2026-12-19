import { Link, useNavigate } from 'react-router-dom';
import { ShieldCheck, Info, Navigation } from 'lucide-react';
import { RouteResponse } from '../../api/client';
import { RouteCandidateCard } from './RouteCandidateCard';
import { formatIst, relativeTime } from '../../lib/time';
import { sourceSummary } from '../data/DataFreshness';

interface RouteResultPanelProps {
  response: RouteResponse;
  selectedCandidateId: string | null;
  onCandidateSelect: (id: string) => void;
}

export function RouteResultPanel({ response, selectedCandidateId, onCandidateSelect }: RouteResultPanelProps) {
  const navigate = useNavigate();
  const selected = response.candidates.find(c => c.id === selectedCandidateId) || response.candidates[0];
  if (!selected) return null;
  const fastest = response.candidates.find(c => c.label === 'Fastest');
  const cleanest = response.candidates.reduce((a, b) => (b.dose_ug < a.dose_ug ? b : a));
  const saving = fastest && fastest.dose_ug > 0 ? (1 - cleanest.dose_ug / fastest.dose_ug) * 100 : 0;
  const extraMin = fastest ? (cleanest.travel_time_s - fastest.travel_time_s) / 60 : 0;

  return (
    <div className="card" style={{ padding: 14, display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', alignItems: 'baseline', justifyContent: 'space-between' }}>
        <h3 style={{ fontSize: 'var(--text-lg)' }}>{response.candidates.length} routes</h3>
        <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>computed in {Math.round(response.compute_ms)} ms</span>
      </div>
      {fastest && cleanest.id !== fastest.id && saving > 0.5 && (
        <div style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', background: 'var(--route-safe-dim)', padding: '8px 10px', borderRadius: 10 }}>
          The cleanest route cuts inhaled PM2.5 by <b style={{ color: 'var(--route-safe)' }}>{saving.toFixed(0)}%</b> versus the fastest,
          for {extraMin >= 0.5 ? `${extraMin.toFixed(0)} extra min` : 'no extra time'}.
        </div>
      )}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
        {response.candidates.map(candidate => (
          <RouteCandidateCard key={candidate.id} candidate={candidate} isSelected={candidate.id === selected.id} onSelect={() => onCandidateSelect(candidate.id)} />
        ))}
      </div>
      <button className="btn-primary" onClick={() => navigate('/go')} style={{ display: 'flex', gap: 8 }}>
        <Navigation size={16} /> Start navigation on {selected.label || 'this route'}
      </button>
      <div style={{ display: 'flex', gap: 8, fontSize: 'var(--text-xs)', color: 'var(--text-muted)', borderTop: '1px solid var(--border-subtle)', paddingTop: 10, lineHeight: 1.5 }}>
        <Info size={14} style={{ flexShrink: 0, marginTop: 2 }} />
        <span>
          Air data {response.data.fetched_at ? <>fetched {formatIst(response.data.fetched_at)} ({relativeTime(response.data.fetched_at)})</> : <b>offline snapshot</b>} from {sourceSummary(response.data)}.
          {' '}Model: {response.model.name}.
        </span>
      </div>
      <Link to={`/audit?hash=${encodeURIComponent(response.stake_hash)}`} style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 'var(--text-xs)', color: 'var(--atmo-cyan)' }}>
        <ShieldCheck size={14} /> Audit record <span className="mono">{response.stake_hash.slice(0, 12)}…</span>
      </Link>
    </div>
  );
}
