import { MapPin } from 'lucide-react';

interface Props {
  title?: string;
  description?: string;
  icon?: React.ReactNode;
}

export function EmptyState({
  title = 'No data yet',
  description,
  icon,
}: Props) {
  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 'var(--sp-3)',
        padding: 'var(--sp-12)',
        color: 'var(--text-muted)',
        textAlign: 'center',
      }}
    >
      {icon || <MapPin size={28} />}
      <p style={{ fontSize: 'var(--text-base)', fontWeight: 'var(--weight-medium)', color: 'var(--text-secondary)' }}>
        {title}
      </p>
      {description && (
        <p style={{ fontSize: 'var(--text-sm)', maxWidth: 360, lineHeight: 'var(--leading-relaxed)' }}>
          {description}
        </p>
      )}
    </div>
  );
}
