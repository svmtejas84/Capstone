import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronDown, ChevronUp } from 'lucide-react';
import { RouteCandidate, RouteResponse } from '../../api/client';
import { RouteScoreBreakdown } from '../insights/RouteScoreBreakdown';
import { formatDistance, formatDose, formatTime } from '../../lib/formatters';
import { pm25Color } from '../../lib/airQuality';

interface Props {
  response: RouteResponse;
  recommended: RouteCandidate;
  stakeHash?: string;
}

const th: React.CSSProperties = { textAlign: 'right', padding: '6px 8px', fontSize: 'var(--text-xs)', color: 'var(--text-muted)', fontWeight: 600 };
const td: React.CSSProperties = { textAlign: 'right', padding: '8px', fontSize: 'var(--text-sm)', borderTop: '1px solid var(--border-subtle)', fontVariantNumeric: 'tabular-nums' };

export function RouteComparison({ response, recommended, stakeHash }: Props) {
  const [expanded, setExpanded] = useState(true);
  return (
    <div className="card" style={{ padding: 16, display: 'flex', flexDirection: 'column', gap: 14 }}>
      <button onClick={() => setExpanded(!expanded)} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontWeight: 600 }}>
        <span>Route-by-route exposure</span>
        {expanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
      </button>
      {expanded && (
        <>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr>
                  <th style={{ ...th, textAlign: 'left' }}>Route</th><th style={th}>Time</th><th style={th}>Distance</th>
                  <th style={th}>Mean PM2.5</th><th style={th}>Peak PM2.5</th><th style={th}>Time above 60</th>
                  <th style={th}>Climb</th><th style={th}>Inhaled</th>
                </tr>
              </thead>
              <tbody>
                {response.candidates.map(c => (
                  <tr key={c.id} style={{ background: c.recommended ? 'var(--route-safe-dim)' : undefined }}>
                    <td style={{ ...td, textAlign: 'left', fontWeight: 600 }}>{c.label}{c.recommended ? ' ✓' : ''}</td>
                    <td style={td}>{formatTime(c.travel_time_s)}</td>
                    <td style={td}>{formatDistance(c.distance_m)}</td>
                    <td style={{ ...td, color: pm25Color(c.mean_concentration_ug_m3), fontWeight: 600 }}>{c.mean_concentration_ug_m3.toFixed(1)}</td>
                    <td style={{ ...td, color: pm25Color(c.max_concentration_ug_m3) }}>{c.max_concentration_ug_m3.toFixed(0)}</td>
                    <td style={td}>{(c.time_above_limit_share * 100).toFixed(0)}%</td>
                    <td style={td}>{c.elevation_gain_m.toFixed(0)} m</td>
                    <td style={{ ...td, fontWeight: 600 }}>{formatDose(c.dose_ug)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0,1fr) minmax(0,1fr)', gap: 24 }}>
            <div>
              <h4 style={{ fontSize: 'var(--text-md)', marginBottom: 8 }}>Why it ranked first</h4>
              <RouteScoreBreakdown score={recommended.explanation.route_score} />
            </div>
            {stakeHash && (
              <div style={{ background: 'var(--surface-deep)', borderRadius: 12, padding: 14 }}>
                <div className="uppercase-label" style={{ marginBottom: 6 }}>Audit record</div>
                <div className="mono" style={{ fontSize: 'var(--text-xs)', wordBreak: 'break-all', marginBottom: 10 }}>{stakeHash}</div>
                <Link to={`/audit?hash=${encodeURIComponent(stakeHash)}`} className="btn-ghost">Verify this route</Link>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
