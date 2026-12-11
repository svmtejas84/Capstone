import { useState } from 'react';
import { CommuterControls } from './CommuterControls';
import { CorridorCapacityChart } from './CorridorCapacityChart';
import { TransportMode } from '../../api/client';
import { useJourneyContext } from '../../context/JourneyContext';

export function EquilibriumPanel() {
  const { routing, equilibrium, runEquilibrium } = useJourneyContext();
  const [commuterCounts, setCommuterCounts] = useState<Record<TransportMode, number>>({
    jogger: 0,
    cyclist: 0,
    two_wheeler: 0,
    car: 0
  });
  const handleAllocate = async () => {
    if (!routing.data) return;
    await runEquilibrium(commuterCounts);
  };

  const loading = equilibrium.status === 'simulating';
  const error = equilibrium.error;
  const response = equilibrium.result;



  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-6)' }}>
      
      <div style={{ background: 'var(--surface-deep)', padding: 'var(--sp-4)', border: '1px solid var(--border-subtle)' }}>
        <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', marginBottom: 'var(--sp-4)' }}>
          When everyone wants the same clean corridor, road capacity runs out. Add commuters for this trip and the deferred-acceptance allocator assigns each one a route, respecting the capacity of every route and every shared road segment. Vulnerable modes (walkers, cyclists) get priority.
        </p>
        <CommuterControls onChange={setCommuterCounts} />
        
        <button 
          onClick={handleAllocate}
          disabled={loading || !routing.data}
          style={{
            width: '100%',
            marginTop: 'var(--sp-6)',
            padding: 'var(--sp-3)',
            background: 'var(--accent)',
            color: 'var(--text-on-accent)', borderRadius: 999,
            textTransform: 'uppercase',
            fontWeight: 600,
            fontSize: 'var(--text-sm)',
            cursor: loading || !routing.data ? 'not-allowed' : 'pointer',
            opacity: loading || !routing.data ? 0.5 : 1,
            border: 'none'
          }}
        >
          {loading ? 'Simulating...' : 'Run Allocation'}
        </button>

        {error && (
          <div style={{ marginTop: 'var(--sp-4)', color: 'var(--high-risk)', fontSize: 'var(--text-sm)' }}>
            {error}
          </div>
        )}
      </div>

      {response && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-4)' }}>
          <div style={{
            padding: 'var(--sp-3)', 
            background: response.matching_applied ? 'rgba(110, 231, 200, 0.1)' : 'var(--surface-overlay)',
            border: `1px solid ${response.matching_applied ? 'var(--route-safe)' : 'var(--border-default)'}`,
            display: 'flex', justifyContent: 'center', alignItems: 'center'
          }}>
            <span style={{ 
              fontSize: 'var(--text-xs)', textTransform: 'uppercase', letterSpacing: '0.1em', fontWeight: 600,
              color: response.matching_applied ? 'var(--route-safe)' : 'var(--text-secondary)'
            }}>
              {response.matching_applied ? 'Matching Applied' : 'Matching Not Applied'}
            </span>
          </div>

          {response.matching_applied && (
            <div style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>
              {Object.values(response.simulated_commuter_counts).reduce((a, b) => a + b, 0)} commuters · {response.unassigned_commuters} could not be placed within capacity.
              {response.cohort_note ? ` ${response.cohort_note}` : ''}
            </div>
          )}
          {response.matching_applied && <CorridorCapacityChart response={response} />}
        </div>
      )}
    </div>
  );
}
