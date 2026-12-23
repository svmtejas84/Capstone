import { Plus, Minus, LocateFixed, Compass } from 'lucide-react';
import maplibregl from 'maplibre-gl';

const btn: React.CSSProperties = {
  width: 40, height: 40, display: 'flex', alignItems: 'center', justifyContent: 'center',
  color: 'var(--text-secondary)', background: 'var(--surface-raised)', borderRadius: 0,
};

/** Google-Maps-style stacked zoom / compass / locate controls. */
export function MapControls({ map }: { map: maplibregl.Map }) {
  return (
    <div style={{ position: 'absolute', right: 16, bottom: 110, display: 'flex', flexDirection: 'column', gap: 10, zIndex: 5 }}>
      <button className="card" style={{ ...btn, borderRadius: 999 }} aria-label="Locate me" onClick={() => {
        navigator.geolocation?.getCurrentPosition(pos => map.flyTo({ center: [pos.coords.longitude, pos.coords.latitude], zoom: 15 }));
      }}><LocateFixed size={18} /></button>
      <button className="card" style={{ ...btn, borderRadius: 999 }} aria-label="Reset north" onClick={() => map.easeTo({ bearing: 0, pitch: 0 })}><Compass size={18} /></button>
      <div className="card" style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden', borderRadius: 12 }}>
        <button style={btn} onClick={() => map.zoomIn()} aria-label="Zoom in"><Plus size={18} /></button>
        <div style={{ height: 1, background: 'var(--border-subtle)', margin: '0 8px' }} />
        <button style={btn} onClick={() => map.zoomOut()} aria-label="Zoom out"><Minus size={18} /></button>
      </div>
    </div>
  );
}
