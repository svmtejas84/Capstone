import { TransportMode } from '../../api/client';
import { useState, useEffect } from 'react';

interface CommuterControlsProps {
  onChange: (counts: Record<TransportMode, number>) => void;
}

export function CommuterControls({ onChange }: CommuterControlsProps) {
  const [counts, setCounts] = useState<Record<TransportMode, number>>({
    jogger: 0,
    cyclist: 0,
    two_wheeler: 0,
    car: 0
  });

  // Debounce changes slightly
  useEffect(() => {
    const t = setTimeout(() => onChange(counts), 300);
    return () => clearTimeout(t);
  }, [counts, onChange]);

  const updateCount = (mode: TransportMode, val: string) => {
    let num = parseInt(val, 10);
    if (isNaN(num) || num < 0) num = 0;
    if (num > 400) num = 400;

    setCounts(prev => ({ ...prev, [mode]: num }));
  };

  const row = (mode: TransportMode, label: string) => (
    <div key={mode} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 'var(--sp-4)' }}>
      <label style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>{label}</label>
      <input 
        type="number" 
        min="0"
        max="400"
        value={counts[mode].toString()}
        onChange={(e) => updateCount(mode, e.target.value)}
        style={{
          width: 80,
          background: 'var(--surface-deep)',
          border: '1px solid var(--border-subtle)',
          color: 'var(--text-primary)',
          padding: 'var(--sp-2)',
          fontSize: 'var(--text-sm)',
          textAlign: 'right',
          fontVariantNumeric: 'tabular-nums'
        }}
      />
    </div>
  );

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-3)' }}>
      <div style={{ fontSize: 'var(--text-xs)', textTransform: 'uppercase', color: 'var(--text-muted)', letterSpacing: '0.05em', marginBottom: 'var(--sp-2)' }}>
        Simulated Demand
      </div>
      {row('jogger', 'Walkers / joggers')}
      {row('cyclist', 'Cyclists')}
      {row('two_wheeler', 'Two-wheelers')}
      {row('car', 'Cars')}
      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>Up to 400 commuters in total; larger cohorts are scaled down proportionally.</div>
    </div>
  );
}
