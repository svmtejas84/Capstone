import { NeuralModelExplanation } from '../../api/client';

interface NeuralExplanationProps {
  explanation: NeuralModelExplanation | null;
}

export function NeuralExplanation({ explanation }: NeuralExplanationProps) {
  if (!explanation || !explanation.available) {
    return (
      <div style={{ padding: 'var(--sp-4)', background: 'var(--surface-deep)', border: '1px dashed var(--border-subtle)', color: 'var(--text-muted)', fontSize: 'var(--text-sm)', fontStyle: 'italic' }}>
        Neural explanation unavailable for this route candidate.
      </div>
    );
  }

  const { feature_attributions, method, target } = explanation;
  const features = Object.entries(feature_attributions).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-4)' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end' }}>
        <h4 style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Feature Attributions</h4>
        <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
          {method} → {target}
        </div>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-2)' }}>
        {features.map(([featureName, value]) => {
          // Normalize bar width based on max absolute value
          const maxVal = Math.max(...features.map(f => Math.abs(f[1])));
          const pct = maxVal > 0 ? (Math.abs(value) / maxVal) * 100 : 0;
          const isPositive = value >= 0;

          return (
            <div key={featureName} style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-xs)' }}>
                <span style={{ color: 'var(--text-secondary)' }}>{featureName}</span>
                <span style={{ color: isPositive ? 'var(--route-safe)' : 'var(--high-risk)', fontVariantNumeric: 'tabular-nums' }}>
                  {value > 0 ? '+' : ''}{value.toFixed(4)}
                </span>
              </div>
              <div style={{ width: '100%', height: 4, background: 'var(--surface-deep)', position: 'relative' }}>
                <div style={{
                  position: 'absolute',
                  top: 0,
                  height: '100%',
                  width: `${pct}%`,
                  background: isPositive ? 'var(--route-safe)' : 'var(--high-risk)',
                  left: isPositive ? '50%' : `calc(50% - ${pct / 2}%)`,
                  transform: isPositive ? 'none' : 'translateX(-100%)' // center origin approximation
                }} />
                {/* Center line */}
                <div style={{ position: 'absolute', left: '50%', top: -2, bottom: -2, width: 1, background: 'var(--border-subtle)' }} />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
