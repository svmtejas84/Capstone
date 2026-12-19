import { Plus, Minus, LocateFixed, Compass } from 'lucide-react';
import maplibregl from 'maplibre-gl';
import { useState } from 'react';
import { locate } from '../../lib/locate';

const btn: React.CSSProperties = {
  width: 40, height: 40, display: 'flex', alignItems: 'center', justifyContent: 'center',
  color: 'var(--text-secondary)', background: 'var(--surface-raised)', borderRadius: 0,
};

/** Google-Maps-style stacked zoom / compass / locate controls. */
export function MapControls({ map }: { map: maplibregl.Map }) {
  const [note, setNote] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const locateMe = async () => {
    setBusy(true);
    setNote(null);
    try {
      const fix = await locate();
      map.flyTo({ center: [fix.lon, fix.lat], zoom: 15 });
    } catch (e) {
      setNote(e instanceof Error ? e.message : 'Could not get your location.');
      window.setTimeout(() => setNote(null), 9000);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div style={{ position: 'absolute', right: 16, bottom: 110, display: 'flex', flexDirection: 'column', gap: 10, zIndex: 5 }}>
      {note && (
        <div role="alert" className="card" style={{ position: 'absolute', right: 52, top: 0, width: 260, padding: '8px 10px', fontSize: 'var(--text-xs)', lineHeight: 1.4, color: 'var(--text-primary)', background: 'var(--surface-raised)' }}>{note}</div>
      )}
      <button className="card" style={{ ...btn, borderRadius: 999, opacity: busy ? 0.6 : 1 }} aria-label="Locate me" disabled={busy} onClick={() => void locateMe()}><LocateFixed size={18} /></button>
      <button className="card" style={{ ...btn, borderRadius: 999 }} aria-label="Reset north" onClick={() => map.easeTo({ bearing: 0, pitch: 0 })}><Compass size={18} /></button>
      <div className="card" style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden', borderRadius: 12 }}>
        <button style={btn} onClick={() => map.zoomIn()} aria-label="Zoom in"><Plus size={18} /></button>
        <div style={{ height: 1, background: 'var(--border-subtle)', margin: '0 8px' }} />
        <button style={btn} onClick={() => map.zoomOut()} aria-label="Zoom out"><Minus size={18} /></button>
      </div>
    </div>
  );
}
