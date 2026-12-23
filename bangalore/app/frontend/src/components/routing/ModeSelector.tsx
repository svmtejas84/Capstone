import { TransportMode } from '../../api/client';
import { Footprints, Bike, Car } from 'lucide-react';

function Scooter({ size = 18 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="5.5" cy="17.5" r="2.5" /><circle cx="18.5" cy="17.5" r="2.5" />
      <path d="M8 17.5h7.5l2-6H20" /><path d="M14 6h2l1.5 5.5" /><path d="M5.5 15 8 11h5" />
    </svg>
  );
}

const MODES: { id: TransportMode; label: string; icon: React.ReactNode }[] = [
  { id: 'jogger', label: 'Walk', icon: <Footprints size={18} /> },
  { id: 'cyclist', label: 'Cycle', icon: <Bike size={18} /> },
  { id: 'two_wheeler', label: '2-wheeler', icon: <Scooter /> },
  { id: 'car', label: 'Car', icon: <Car size={18} /> },
];

export const MODE_LABEL: Record<TransportMode, string> = { jogger: 'Walk / jog', cyclist: 'Cycle', two_wheeler: 'Two-wheeler', car: 'Car' };

/** Google-Maps-style travel-mode tabs. */
export function ModeSelector({ value, onChange }: { value: TransportMode; onChange: (mode: TransportMode) => void }) {
  return (
    <div role="tablist" aria-label="Travel mode" style={{ display: 'flex', gap: 6 }}>
      {MODES.map(mode => {
        const selected = value === mode.id;
        return (
          <button key={mode.id} role="tab" aria-selected={selected} title={mode.label} onClick={() => onChange(mode.id)}
            style={{
              flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6, padding: '8px 6px',
              borderRadius: 999, fontSize: 'var(--text-xs)', fontWeight: 600,
              background: selected ? 'var(--accent-dim)' : 'transparent',
              color: selected ? 'var(--accent)' : 'var(--text-secondary)',
              border: `1px solid ${selected ? 'var(--accent)' : 'transparent'}`,
            }}>
            {mode.icon}
            <span className="mode-label">{mode.label}</span>
          </button>
        );
      })}
      <style>{`@media (max-width: 1150px) { .mode-label { display: none; } }`}</style>
    </div>
  );
}
