import { useEffect, useRef, useState } from 'react';
import { RefreshCw, Database, ChevronDown, CloudSun, Radio, Cpu, AlertTriangle } from 'lucide-react';
import { DataSource, DataStatus } from '../../api/client';
import { forceRefresh, useDataStatus } from '../../hooks/useDataStatus';
import { formatIst, relativeTime } from '../../lib/time';

const MODE_LABEL: Record<string, string> = {
  live: 'Live',
  'model-only': 'Model only',
  cached: 'Cached',
  offline: 'Offline snapshot',
};

const MODE_COLOR: Record<string, string> = {
  live: 'var(--route-safe)',
  'model-only': 'var(--atmo-cyan)',
  cached: 'var(--caution)',
  offline: 'var(--high-risk)',
};

const STATUS_COLOR: Record<string, string> = {
  ok: 'var(--route-safe)', empty: 'var(--caution)', skipped: 'var(--text-muted)', error: 'var(--high-risk)', pending: 'var(--text-muted)',
};

function useNow(ms = 30_000) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => { const t = window.setInterval(() => setNow(Date.now()), ms); return () => window.clearInterval(t); }, [ms]);
  return now;
}

function SourceIcon({ kind }: { kind: string }) {
  if (kind === 'weather') return <CloudSun size={14} />;
  if (kind === 'model') return <Cpu size={14} />;
  return <Radio size={14} />;
}

export function sourceSummary(status: DataStatus | null): string {
  if (!status) return 'connecting…';
  const ok = status.sources.filter(s => s.status === 'ok');
  if (!ok.length) return status.mode === 'offline' ? 'bundled research snapshot' : 'no source answered';
  return ok.map(s => s.name.replace(/ \(.*\)$/, '').replace(' ground monitors', '')).join(', ');
}

function SourceRow({ s }: { s: DataSource }) {
  return (
    <div style={{ display: 'grid', gridTemplateColumns: '18px 1fr auto', gap: 8, alignItems: 'start', padding: '8px 0', borderTop: '1px solid var(--border-subtle)' }}>
      <span style={{ color: STATUS_COLOR[s.status] ?? 'var(--text-muted)', marginTop: 2 }}><SourceIcon kind={s.kind} /></span>
      <div style={{ minWidth: 0 }}>
        <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, color: 'var(--text-primary)' }}>{s.name}</div>
        <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>{s.detail || s.status}</div>
        {s.url && s.url.startsWith('http') && (
          <div className="mono" style={{ fontSize: 10, color: 'var(--text-muted)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{s.url}</div>
        )}
      </div>
      <div style={{ textAlign: 'right', fontSize: 'var(--text-xs)', color: 'var(--text-muted)', whiteSpace: 'nowrap' }}>
        <div style={{ color: STATUS_COLOR[s.status], fontWeight: 600, textTransform: 'capitalize' }}>{s.status}</div>
        {s.latest_observation && <div title="Latest observation time">obs {formatIst(s.latest_observation)}</div>}
      </div>
    </div>
  );
}

/** Full provenance card: when the air data was fetched, from which sources, and when it refreshes. */
export function DataProvenance({ status, compact = false }: { status: DataStatus | null; compact?: boolean }) {
  const { refreshing } = useDataStatus();
  const now = useNow();
  if (!status) {
    return <div style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>Waiting for the backend…</div>;
  }
  const mode = status.mode;
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
        <span className="pill" style={{ color: MODE_COLOR[mode], borderColor: 'currentColor', background: 'transparent' }}>
          <span style={{ width: 7, height: 7, borderRadius: 99, background: 'currentColor', animation: mode === 'live' ? 'pulse-dot 2s infinite' : undefined }} />
          {MODE_LABEL[mode] ?? mode}
        </span>
        <button className="btn-ghost" onClick={() => void forceRefresh()} disabled={refreshing} style={{ display: 'inline-flex', alignItems: 'center', gap: 6, padding: '5px 10px', fontSize: 'var(--text-xs)' }}>
          <RefreshCw size={12} style={{ animation: refreshing ? 'spin 1s linear infinite' : undefined }} /> {refreshing ? 'Fetching…' : 'Fetch now'}
        </button>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'auto 1fr', columnGap: 12, rowGap: 2, fontSize: 'var(--text-sm)' }}>
        <span style={{ color: 'var(--text-muted)' }}>Last fetched</span>
        <span style={{ fontWeight: 600 }}>
          {status.fetched_at ? <>{formatIst(status.fetched_at, true)} <span style={{ color: 'var(--text-muted)', fontWeight: 400 }}>({relativeTime(status.fetched_at, now)})</span></> : 'never (no live source has answered yet)'}
        </span>
        <span style={{ color: 'var(--text-muted)' }}>From</span>
        <span>{sourceSummary(status)}</span>
        {status.last_attempt_at && status.last_attempt_at !== status.fetched_at && (<>
          <span style={{ color: 'var(--text-muted)' }}>Last try</span>
          <span>{formatIst(status.last_attempt_at)} ({relativeTime(status.last_attempt_at, now)})</span>
        </>)}
        {status.next_refresh_at && (<>
          <span style={{ color: 'var(--text-muted)' }}>Next fetch</span>
          <span>{formatIst(status.next_refresh_at)} · every {status.refresh_minutes} min</span>
        </>)}
      </div>
      {status.notice && (
        <div style={{ display: 'flex', gap: 8, fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', background: 'var(--caution-dim)', padding: '8px 10px', borderRadius: 'var(--radius-sm)' }}>
          <AlertTriangle size={14} color="var(--caution)" style={{ flexShrink: 0, marginTop: 1 }} /> {status.notice}
        </div>
      )}
      {!compact && <div>{status.sources.map(s => <SourceRow key={s.id} s={s} />)}</div>}
    </div>
  );
}

/** Compact chip for the top bar; opens the provenance card. */
export function DataFreshnessChip() {
  const { status, error } = useDataStatus();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const now = useNow();

  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false); };
    document.addEventListener('mousedown', close);
    return () => document.removeEventListener('mousedown', close);
  }, [open]);

  const mode = error ? 'offline' : status?.mode ?? 'offline';
  const label = error ? 'Backend offline'
    : !status ? 'Connecting…'
    : status.fetched_at ? `Data ${relativeTime(status.fetched_at, now)} · ${sourceSummary(status)}`
    : 'Offline snapshot';

  return (
    <div ref={ref} style={{ position: 'relative' }}>
      <button onClick={() => setOpen(o => !o)} className="pill" title="Where the air data comes from" style={{ cursor: 'pointer', maxWidth: 360 }}>
        <Database size={12} color={MODE_COLOR[mode]} />
        <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{label}</span>
        <ChevronDown size={12} />
      </button>
      {open && (
        <div className="card" style={{ position: 'absolute', right: 0, top: 'calc(100% + 8px)', width: 400, padding: 16, zIndex: 900 }}>
          <div className="uppercase-label" style={{ marginBottom: 8 }}>Air data provenance</div>
          {error ? <div style={{ color: 'var(--high-risk)', fontSize: 'var(--text-sm)' }}>{error}</div> : <DataProvenance status={status} />}
        </div>
      )}
    </div>
  );
}
