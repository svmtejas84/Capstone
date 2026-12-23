import { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AuditPanel } from '../components/audit/AuditPanel';
import { AuditVerification } from '../components/audit/AuditVerification';
import { getAudit, getRecentAudits, AuditResponse, AuditSummary } from '../api/client';
import { formatIst } from '../lib/time';
import { useJourneyContext } from '../context/JourneyContext';
export function AuditPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialHash = searchParams.get('hash') || '';
  
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [audit, setAudit] = useState<AuditResponse | null>(null);
  const [currentHash, setCurrentHash] = useState<string>('');
  
  const [sessionHash, setSessionHash] = useState<string | null>(null);

  const { routing, equilibrium } = useJourneyContext();
  const currentData = equilibrium.result || routing.data;
  const [recent, setRecent] = useState<AuditSummary[]>([]);
  useEffect(() => { getRecentAudits(8).then(r => setRecent(r.records)).catch(() => {}); }, [audit]);

  useEffect(() => {
    if (currentData && currentData.stake_hash) {
      setSessionHash(currentData.stake_hash);
    } else {
      setSessionHash(null);
    }

    // Auto-verify if hash in URL
    if (initialHash) {
      handleVerify(initialHash);
    }
  }, []);

  const handleVerify = async (hash: string) => {
    setLoading(true);
    setError(null);
    setAudit(null);
    setCurrentHash(hash);
    setSearchParams({ hash });

    try {
      const resp = await getAudit(hash);
      setAudit(resp);
    } catch (err: any) {
      if (err.status === 404) {
        setError('Audit record not found');
      } else {
        setError(err?.message || 'Audit service unavailable');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ flex: 1, overflowY: 'auto', padding: '48px 0' }}>
      <div style={{ maxWidth: 800, margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 'var(--sp-8)', padding: '0 var(--sp-6)' }}>
        
        <header>
          <h1 style={{ fontSize: 'var(--text-3xl)', marginBottom: 'var(--sp-2)' }}>Route audit</h1>
          <p style={{ color: 'var(--text-secondary)' }}>Each route is stored with a fingerprint of the air data it was planned on, under the SHA-256 hash of that record. Verifying re-computes the hash from the stored record.</p>
        </header>

        {sessionHash && !initialHash && !audit && (
          <div className="card" style={{ padding: 'var(--sp-4)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12 }}>
            <div>
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Route verified by audit trail</div>
              <div style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--text-xs)', marginTop: 'var(--sp-1)', wordBreak: 'break-all' }}>{sessionHash}</div>
            </div>
            <button 
              onClick={() => handleVerify(sessionHash)}
              className="btn-primary" style={{ whiteSpace: 'nowrap', padding: '8px 14px', fontSize: 'var(--text-sm)' }}
            >
              Verify Latest Route
            </button>
          </div>
        )}

        <AuditPanel initialHash={initialHash} onVerify={handleVerify} loading={loading} />

        {error && (
          <div style={{ padding: 'var(--sp-6)', background: 'rgba(255, 123, 115, 0.1)', border: '1px solid var(--high-risk)', color: 'var(--high-risk)', textAlign: 'center' }}>
            {error}
          </div>
        )}

        {audit && (
          <AuditVerification audit={audit} hash={currentHash} />
        )}
        {recent.length > 0 && (
          <div className="card" style={{ padding: 16 }}>
            <div className="uppercase-label" style={{ marginBottom: 8 }}>Recent routes</div>
            {recent.map(r => (
              <button key={r.stake_hash} onClick={() => handleVerify(r.stake_hash)} style={{ width: '100%', display: 'grid', gridTemplateColumns: '1fr auto auto', gap: 12, padding: '8px 4px', borderTop: '1px solid var(--border-subtle)', textAlign: 'left', fontSize: 'var(--text-sm)' }}>
                <span className="mono" style={{ fontSize: 'var(--text-xs)', overflow: 'hidden', textOverflow: 'ellipsis' }}>{r.stake_hash}</span>
                <span style={{ color: 'var(--text-secondary)' }}>{r.label ?? ''} {r.mode ? `· ${r.mode.replace('_', '-')}` : ''}</span>
                <span style={{ color: 'var(--text-muted)' }}>{formatIst(r.timestamp, true)}</span>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
