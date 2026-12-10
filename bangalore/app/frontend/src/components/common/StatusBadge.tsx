interface Props {
  label: string;
  variant?: 'success' | 'warning' | 'error' | 'info' | 'neutral';
}

const VARIANT_STYLES: Record<string, { bg: string; color: string; border: string }> = {
  success: { bg: 'var(--route-safe-dim)', color: 'var(--route-safe)', border: 'rgba(110,231,200,0.3)' },
  warning: { bg: 'var(--caution-dim)', color: 'var(--caution)', border: 'rgba(255,196,107,0.3)' },
  error:   { bg: 'var(--high-risk-dim)', color: 'var(--high-risk)', border: 'rgba(255,123,115,0.3)' },
  info:    { bg: 'var(--atmo-cyan-dim)', color: 'var(--atmo-cyan)', border: 'rgba(141,231,242,0.3)' },
  neutral: { bg: 'var(--border-subtle)', color: 'var(--text-secondary)', border: 'var(--border-default)' },
};

export function StatusBadge({ label, variant = 'neutral' }: Props) {
  const s = VARIANT_STYLES[variant] || VARIANT_STYLES.neutral;
  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        padding: '2px 10px',
        fontSize: 'var(--text-xs)',
        fontWeight: 'var(--weight-semibold)',
        letterSpacing: '0.03em',
        textTransform: 'uppercase',
        borderRadius: 'var(--radius-full)',
        background: s.bg,
        color: s.color,
        border: `1px solid ${s.border}`,
      }}
    >
      {label}
    </span>
  );
}
