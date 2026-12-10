import { RouteScoreExplanation } from '../../api/client';

interface RouteScoreBreakdownProps {
  score: RouteScoreExplanation;
}

export function RouteScoreBreakdown({ score }: RouteScoreBreakdownProps) {
  const isDosePositive = score.dose_contribution >= 0;
  const isDistPositive = score.distance_contribution >= 0;

  const Row = ({ label, value, color, isTotal = false }: { label: string; value: number; color?: string; isTotal?: boolean }) => (
    <div style={{ 
      display: 'flex', 
      justifyContent: 'space-between', 
      padding: 'var(--sp-3) var(--sp-4)',
      borderTop: isTotal ? '1px solid var(--border-default)' : 'none',
      background: isTotal ? 'var(--surface-raised)' : 'transparent',
      fontWeight: isTotal ? 600 : 400,
      color: isTotal ? 'var(--text-primary)' : 'var(--text-secondary)'
    }}>
      <span>{label}</span>
      <span style={{ color, fontVariantNumeric: 'tabular-nums' }}>
        {value > 0 && !isTotal ? '+' : ''}{value.toFixed(2)}
      </span>
    </div>
  );

  return (
    <div style={{ 
      background: 'var(--surface-deep)', 
      border: '1px solid var(--border-subtle)', 
      borderRadius: 'var(--radius-sm)'
    }}>
      <Row label="Base Score" value={score.base_score} />
      <Row 
        label="Dose Contribution" 
        value={score.dose_contribution} 
        color={isDosePositive ? 'var(--high-risk)' : 'var(--route-safe)'}
      />
      <Row 
        label="Distance Contribution" 
        value={score.distance_contribution} 
        color={isDistPositive ? 'var(--high-risk)' : 'var(--text-secondary)'} 
      />
      <Row label="Final Score" value={score.final_score} isTotal />
    </div>
  );
}
