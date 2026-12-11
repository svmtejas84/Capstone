import { AlertCircle, RefreshCw } from 'lucide-react';

interface Props {
  message: string;
  onRetry?: () => void;
  compact?: boolean;
}

export function ErrorState({ message, onRetry, compact }: Props) {
  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 'var(--sp-3)',
        padding: compact ? 'var(--sp-4)' : 'var(--sp-12)',
        color: 'var(--text-secondary)',
        textAlign: 'center',
      }}
    >
      <AlertCircle size={compact ? 20 : 28} color="var(--high-risk)" />
      <p style={{ fontSize: 'var(--text-sm)', maxWidth: 400, lineHeight: 'var(--leading-relaxed)' }}>
        {message}
      </p>
      {onRetry && (
        <button
          onClick={onRetry}
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 'var(--sp-2)',
            padding: 'var(--sp-2) var(--sp-4)',
            fontSize: 'var(--text-sm)',
            color: 'var(--route-safe)',
            border: '1px solid var(--border-default)',
            borderRadius: 'var(--radius-md)',
            cursor: 'pointer',
            background: 'transparent',
            transition: 'background var(--duration-fast) var(--ease-out)',
          }}
          onMouseEnter={(e) => (e.currentTarget.style.background = 'var(--surface-hover)')}
          onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
        >
          <RefreshCw size={14} />
          Retry
        </button>
      )}
    </div>
  );
}
