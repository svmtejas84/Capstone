import { useState } from 'react';
import { Search } from 'lucide-react';

interface AuditPanelProps {
  initialHash: string;
  onVerify: (hash: string) => void;
  loading: boolean;
}

export function AuditPanel({ initialHash, onVerify, loading }: AuditPanelProps) {
  const [hash, setHash] = useState(initialHash);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (hash.trim()) {
      onVerify(hash.trim());
    }
  };

  return (
    <div className="card" style={{ padding: 'var(--sp-5)' }}>
      <h2 style={{ fontSize: 'var(--text-lg)', marginBottom: 'var(--sp-2)' }}>Verify Decision</h2>
      <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', marginBottom: 'var(--sp-6)' }}>
        Enter an Audit ID (stake hash) to verify the integrity and parameters of a route decision against the cryptographic record.
      </p>

      <form onSubmit={handleSubmit} style={{ display: 'flex', gap: 'var(--sp-3)' }}>
        <input 
          type="text" 
          placeholder="Enter Audit ID..."
          value={hash}
          onChange={(e) => setHash(e.target.value)}
          style={{
            flex: 1,
            background: 'var(--surface-raised)',
            border: '1px solid var(--border-default)',
            color: 'var(--text-primary)',
            padding: 'var(--sp-3)',
            fontFamily: 'var(--font-mono)',
            fontSize: 'var(--text-sm)'
          }}
        />
        <button 
          type="submit"
          disabled={loading || !hash.trim()}
          style={{
            background: 'var(--accent)',
            color: 'var(--text-on-accent)',
            border: 'none', borderRadius: 999,
            padding: '0 var(--sp-6)',
            fontWeight: 600,
            textTransform: 'uppercase',
            letterSpacing: '0.05em',
            display: 'flex', alignItems: 'center', gap: 'var(--sp-2)',
            cursor: loading || !hash.trim() ? 'not-allowed' : 'pointer',
            opacity: loading || !hash.trim() ? 0.5 : 1
          }}
        >
          <Search size={16} />
          {loading ? 'Verifying...' : 'Verify'}
        </button>
      </form>
    </div>
  );
}
