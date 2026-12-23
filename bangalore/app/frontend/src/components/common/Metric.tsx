interface Props {
  label: string;
  value: string | number;
  unit?: string;
  size?: 'sm' | 'md' | 'lg';
  accent?: boolean;
}

export function Metric({ label, value, unit, size = 'md', accent }: Props) {
  const sizes = {
    sm: { value: 'var(--text-md)', label: 'var(--text-xs)' },
    md: { value: 'var(--text-xl)', label: 'var(--text-xs)' },
    lg: { value: 'var(--text-3xl)', label: 'var(--text-sm)' },
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
      <span
        style={{
          fontSize: sizes[size].label,
          color: 'var(--text-muted)',
          textTransform: 'uppercase',
          letterSpacing: '0.06em',
          fontWeight: 'var(--weight-medium)',
        }}
      >
        {label}
      </span>
      <span
        style={{
          fontSize: sizes[size].value,
          fontWeight: 'var(--weight-semibold)',
          fontFamily: 'var(--font-ui)',
          color: accent ? 'var(--route-safe)' : 'var(--text-primary)',
          fontVariantNumeric: 'tabular-nums',
        }}
      >
        {value}
        {unit && (
          <span
            style={{
              fontSize: 'var(--text-xs)',
              color: 'var(--text-muted)',
              marginLeft: '4px',
              fontWeight: 'var(--weight-regular)',
            }}
          >
            {unit}
          </span>
        )}
      </span>
    </div>
  );
}
