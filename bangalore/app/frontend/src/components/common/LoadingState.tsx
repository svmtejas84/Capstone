import { Loader2 } from 'lucide-react';

interface Props {
  message?: string;
  compact?: boolean;
}

export function LoadingState({ message = 'Loading...', compact }: Props) {
  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 'var(--sp-3)',
        padding: compact ? 'var(--sp-6)' : 'var(--sp-16)',
        color: 'var(--text-secondary)',
      }}
    >
      <Loader2
        size={compact ? 20 : 28}
        style={{ animation: 'spin 1s linear infinite' }}
      />
      <span style={{ fontSize: 'var(--text-sm)' }}>{message}</span>
      <style>{`@keyframes spin { to { transform: rotate(360deg) } }`}</style>
    </div>
  );
}
