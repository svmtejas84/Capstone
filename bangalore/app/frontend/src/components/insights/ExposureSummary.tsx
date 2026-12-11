import { RouteResponse, RouteCandidate } from '../../api/client';
import { formatDistance, formatTime, formatDose, formatConcentration } from '../../lib/formatters';

interface ExposureSummaryProps {
  response: RouteResponse;
}

export function ExposureSummary({ response }: ExposureSummaryProps) {
  // 1. Find recommended
  let recommended = response.candidates.find(c => c.recommended);
  let isFallback = false;
  if (!recommended) {
    recommended = [...response.candidates].sort((a, b) => a.preference_rank - b.preference_rank)[0];
    isFallback = true;
  }

  // 2. Find baseline (shortest distance)
  const baseline = [...response.candidates].sort((a, b) => a.distance_m - b.distance_m)[0];

  if (!recommended || !baseline) return null;

  const isSameRoute = recommended.id === baseline.id;

  // Calculate Dose Reduction
  let doseReductionText = '';
  if (!isSameRoute && baseline.dose_ug > 0) {
    const diff = baseline.dose_ug - recommended.dose_ug;
    if (diff > 0) {
      const pct = (diff / baseline.dose_ug) * 100;
      doseReductionText = `Lower estimated inhaled dose (${pct.toFixed(0)}% reduction)`;
    } else if (diff < 0) {
      doseReductionText = `Higher estimated inhaled dose than baseline`;
    } else {
      doseReductionText = `Similar estimated inhaled dose`;
    }
  }

  const MetricCol = ({ label, value, highlight = false }: { label: string; value: string; highlight?: boolean }) => (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-1)' }}>
      <span style={{ fontSize: '0.65rem', textTransform: 'uppercase', color: 'var(--text-muted)' }}>{label}</span>
      <span style={{ 
        fontSize: 'var(--text-xl)', 
        fontWeight: highlight ? 600 : 400,
        color: highlight ? 'var(--route-safe)' : 'var(--text-primary)'
      }}>{value}</span>
    </div>
  );

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-8)' }}>
      
      {isSameRoute ? (
        <div style={{ 
          background: 'var(--surface-raised)', padding: 'var(--sp-6)', 
          borderLeft: '4px solid var(--text-secondary)'
        }}>
          <h3 style={{ fontSize: 'var(--text-lg)', marginBottom: 'var(--sp-4)' }}>Both criteria selected the same available route.</h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 'var(--sp-6)' }}>
            <MetricCol label="Distance" value={formatDistance(recommended.distance_m)} />
            <MetricCol label="Time" value={formatTime(recommended.travel_time_s)} />
            <MetricCol label="Dose" value={formatDose(recommended.dose_ug)} highlight />
            <MetricCol label="Concentration" value={formatConcentration(recommended.mean_concentration_ug_m3)} />
          </div>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--sp-8)', borderTop: '1px solid var(--border-subtle)', borderBottom: '1px solid var(--border-subtle)', padding: 'var(--sp-8) 0' }}>
          
          {/* Recommended Route */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-6)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--sp-3)' }}>
              <div style={{ width: 12, height: 12, background: 'var(--route-safe)', borderRadius: '50%' }} />
              <h3 style={{ fontSize: 'var(--text-sm)', letterSpacing: '0.1em', textTransform: 'uppercase', color: 'var(--route-safe)' }}>
                Our Toxicity-Aware Route {isFallback && '(Fallback)'}
              </h3>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--sp-6)' }}>
              <MetricCol label="Distance" value={formatDistance(recommended.distance_m)} />
              <MetricCol label="Time" value={formatTime(recommended.travel_time_s)} />
              <MetricCol label="Dose" value={formatDose(recommended.dose_ug)} highlight />
              <MetricCol label="Concentration" value={formatConcentration(recommended.mean_concentration_ug_m3)} />
            </div>
            {doseReductionText && (
              <div style={{ marginTop: 'var(--sp-2)', fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', fontStyle: 'italic' }}>
                {doseReductionText}
              </div>
            )}
          </div>

          {/* Baseline Route */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-6)', paddingLeft: 'var(--sp-8)', borderLeft: '1px solid var(--border-subtle)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--sp-3)' }}>
              <div style={{ width: 12, height: 12, background: 'var(--text-secondary)', borderRadius: '50%' }} />
              <h3 style={{ fontSize: 'var(--text-sm)', letterSpacing: '0.1em', textTransform: 'uppercase', color: 'var(--text-secondary)' }}>
                Conventional Baseline
              </h3>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--sp-6)' }}>
              <MetricCol label="Distance" value={formatDistance(baseline.distance_m)} />
              <MetricCol label="Time" value={formatTime(baseline.travel_time_s)} />
              <MetricCol label="Dose" value={formatDose(baseline.dose_ug)} />
              <MetricCol label="Concentration" value={formatConcentration(baseline.mean_concentration_ug_m3)} />
            </div>
            <div style={{ marginTop: 'var(--sp-2)', fontSize: 'var(--text-sm)', color: 'var(--text-muted)' }}>
              Shortest distance candidate
            </div>
          </div>

        </div>
      )}

    </div>
  );
}
