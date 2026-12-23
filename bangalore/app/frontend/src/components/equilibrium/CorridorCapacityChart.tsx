import { RouteResponse } from '../../api/client';
import { formatDose, formatDistance } from '../../lib/formatters';

interface CorridorCapacityChartProps {
  response: RouteResponse;
}

export function CorridorCapacityChart({ response }: CorridorCapacityChartProps) {
  if (!response.route_capacities) return null;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-4)' }}>
      <div style={{ fontSize: 'var(--text-xs)', textTransform: 'uppercase', color: 'var(--text-muted)', letterSpacing: '0.05em' }}>
        Corridor Capacities
      </div>
      
      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-4)' }}>
        {Object.entries(response.route_capacities).map(([corridorId, capacity]) => {
          // Find the candidate matching this corridor
          const candidate = response.candidates.find(c => c.id === corridorId);
          const isSelected = response.stable_corridor_id === corridorId;
          const assignedCount = Object.values(candidate?.assigned ?? {}).reduce((a, b) => a + (b ?? 0), 0);
          
          // Only show visualization if we have capacity and assignment logic
          const pct = capacity > 0 ? Math.min((assignedCount / capacity) * 100, 100) : 0;

          return (
            <div key={corridorId} style={{ 
              background: 'var(--surface-raised)', borderRadius: 12,
              border: isSelected ? '1px solid var(--route-safe)' : '1px solid var(--border-subtle)',
              padding: 'var(--sp-4)',
              display: 'flex', flexDirection: 'column', gap: 'var(--sp-2)'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: 'var(--text-sm)', color: isSelected ? 'var(--route-safe)' : 'var(--text-primary)', fontWeight: isSelected ? 600 : 400 }}>
                  {candidate?.label || corridorId}
                </span>
                {isSelected && (
                  <span style={{ fontSize: 'var(--text-xs)', color: 'var(--route-safe)', background: 'rgba(110, 231, 200, 0.1)', padding: '2px 6px', borderRadius: 2 }}>
                    Your assignment
                  </span>
                )}
              </div>

              {/* Progress bar representing capacity utilization */}
              <div style={{ width: '100%', height: 8, background: 'var(--surface-overlay)', borderRadius: 4, position: 'relative', overflow: 'hidden', marginTop: 'var(--sp-2)' }}>
                <div style={{ 
                  position: 'absolute', top: 0, left: 0, height: '100%', width: `${pct}%`, 
                  background: isSelected ? 'var(--route-safe)' : 'var(--text-secondary)'
                }} />
              </div>

              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
                <span>{assignedCount.toLocaleString()} assigned</span>
                <span>{capacity.toLocaleString()} capacity limit</span>
              </div>
              
              {candidate && Object.keys(candidate.assigned).length > 0 && (
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                  {Object.entries(candidate.assigned).map(([m, n]) => `${n} ${m.replace('_', '-')}${n === 1 ? '' : 's'}`).join(' · ')}
                </div>
              )}
              {candidate && (
                <div style={{ display: 'flex', gap: 'var(--sp-4)', fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', marginTop: 'var(--sp-2)', borderTop: '1px solid var(--border-default)', paddingTop: 'var(--sp-2)' }}>
                  <span>Dist: {formatDistance(candidate.distance_m)}</span>
                  <span>Dose: {formatDose(candidate.dose_ug)}</span>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
