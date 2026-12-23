import { AuditResponse } from '../../api/client';
import { useState } from 'react';
import { ChevronDown, ChevronUp, CheckCircle, XCircle } from 'lucide-react';

interface AuditVerificationProps {
  audit: AuditResponse;
  hash: string;
}

export function AuditVerification({ audit, hash }: AuditVerificationProps) {
  const [showTechnical, setShowTechnical] = useState(false);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-6)' }}>
      
      {/* Status Header */}
      <div style={{ 
        display: 'flex', alignItems: 'center', gap: 'var(--sp-4)', 
        padding: 'var(--sp-6)', 
        background: audit.valid ? 'var(--route-safe-dim)' : 'var(--high-risk-dim)', borderRadius: 16,
        border: `1px solid ${audit.valid ? 'var(--route-safe)' : 'var(--high-risk)'}` 
      }}>
        {audit.valid ? <CheckCircle color="var(--route-safe)" size={32} /> : <XCircle color="var(--high-risk)" size={32} />}
        <div style={{ display: 'flex', flexDirection: 'column' }}>
          <span style={{ fontSize: 'var(--text-2xl)', fontWeight: 700, color: audit.valid ? 'var(--route-safe)' : 'var(--high-risk)', letterSpacing: '0.03em' }}>
            {audit.valid ? 'Verified' : audit.found ? 'Tampered' : 'Not found'}
          </span>
          <span style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>
            {audit.valid
              ? 'The stored record re-hashes to this ID: route, air-data fingerprint and time are unchanged.'
              : audit.reason ?? 'This route could not be verified against the stored audit record.'}
          </span>
        </div>
      </div>

      {/* Basic Metadata */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--sp-4)' }}>
        <div>
          <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Audit ID</div>
          <div style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--text-sm)', color: 'var(--text-primary)', wordBreak: 'break-all' }}>{hash}</div>
        </div>
        {audit.meta && typeof audit.meta.data_fetched_at !== 'undefined' && (
          <div>
            <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Air data used</div>
            <div style={{ fontSize: 'var(--text-sm)', color: 'var(--text-primary)' }}>
              {audit.meta.data_fetched_at ? `fetched ${new Date(String(audit.meta.data_fetched_at)).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' })} IST` : 'offline snapshot'} ({String(audit.meta.data_mode)})
            </div>
          </div>
        )}
        {audit.stored_in && (
          <div>
            <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Stored in</div>
            <div style={{ fontSize: 'var(--text-sm)', color: 'var(--text-primary)' }}>{audit.stored_in}</div>
          </div>
        )}
        {audit.timestamp && (
          <div>
            <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Recorded Time</div>
            <div style={{ fontSize: 'var(--text-sm)', color: 'var(--text-primary)' }}>{new Date(audit.timestamp).toLocaleString()}</div>
          </div>
        )}
      </div>

      {/* Fingerprint / Route Representation */}
      {audit.valid && audit.route && (
        <div style={{ padding: 'var(--sp-4)', background: 'var(--surface-deep)', border: '1px dashed var(--border-subtle)' }}>
          <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', textTransform: 'uppercase', marginBottom: 'var(--sp-2)' }}>Route Representation (First 3 Nodes)</div>
          <div style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--text-xs)', color: 'var(--text-muted)' }}>
            {audit.route.slice(0, 3).map(c => `[${c[0].toFixed(4)}, ${c[1].toFixed(4)}]`).join(' → ')}
            {audit.route.length > 3 && ' ...'}
          </div>
        </div>
      )}

      {/* Technical Record Expandable */}
      <div style={{ borderTop: '1px solid var(--border-default)', paddingTop: 'var(--sp-4)' }}>
        <button 
          onClick={() => setShowTechnical(!showTechnical)}
          style={{ 
            display: 'flex', alignItems: 'center', gap: 'var(--sp-2)', 
            background: 'transparent', border: 'none', color: 'var(--text-secondary)', 
            fontSize: 'var(--text-sm)', cursor: 'pointer', textTransform: 'uppercase', letterSpacing: '0.05em' 
          }}
        >
          {showTechnical ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
          Technical Record
        </button>

        {showTechnical && (
          <div style={{ marginTop: 'var(--sp-4)', display: 'flex', flexDirection: 'column', gap: 'var(--sp-4)' }}>
            {audit.env_seed && (
              <div>
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Environment Seed</div>
                <div style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--text-sm)', color: 'var(--text-primary)' }}>{audit.env_seed}</div>
              </div>
            )}
            
            {audit.meta && (
              <div>
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>Metadata</div>
                <pre style={{ background: 'var(--ink)', padding: 'var(--sp-3)', fontSize: 'var(--text-xs)', overflowX: 'auto', border: '1px solid var(--border-default)' }}>
                  {JSON.stringify(audit.meta, null, 2)}
                </pre>
              </div>
            )}
          </div>
        )}
      </div>

    </div>
  );
}
