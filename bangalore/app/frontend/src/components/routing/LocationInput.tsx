import { useState, useEffect, useRef } from 'react';
import { MapPin, X, LocateFixed, Radio } from 'lucide-react';
import { searchLocation, resolveLocation, nameForPoint, GeocodeResult } from '../../api/geocoder';
import { useGeolocation } from '../../hooks/useGeolocation';

interface LocationInputProps {
  label: string;
  value: { display_name: string; lat: number; lon: number } | null;
  onChange: (value: { display_name: string; lat: number; lon: number } | null) => void;
  placeholder?: string;
  marker: 'origin' | 'destination';
}

export function LocationInput({ label, value, onChange, placeholder = 'Search Bengaluru', marker }: LocationInputProps) {
  const [query, setQuery] = useState(value?.display_name || '');
  const [results, setResults] = useState<GeocodeResult[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [provider, setProvider] = useState<'google' | 'osm'>('osm');
  const [resolveError, setResolveError] = useState<string | null>(null);
  const [showDropdown, setShowDropdown] = useState(false);
  const timeoutRef = useRef<number | null>(null);
  const { getCurrentLocation, loading: geoLoading } = useGeolocation();

  useEffect(() => { setQuery(value ? value.display_name : ''); }, [value]);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setQuery(val);
    if (timeoutRef.current) window.clearTimeout(timeoutRef.current);
    if (val.trim().length < 2) { setResults([]); return; }
    setShowDropdown(true);
    setIsSearching(true);
    timeoutRef.current = window.setTimeout(async () => {
      const r = await searchLocation(val);
      setResults(r.results);
      setProvider(r.provider);
      setIsSearching(false);
    }, 300);
  };

  const handleSelect = async (result: GeocodeResult) => {
    setQuery(result.display_name);
    setShowDropdown(false);
    setResolveError(null);
    try {
      onChange(await resolveLocation(result));
    } catch (e) {
      setResolveError(e instanceof Error ? e.message : 'Could not find that place.');
      onChange(null);
    }
  };

  const handleUseCurrentLocation = async () => {
    try {
      setShowDropdown(false);
      setResolveError(null);
      setQuery('Detecting location…');
      const [lat, lon] = await getCurrentLocation();
      onChange({ display_name: 'Your location', lat, lon });
      const name = await nameForPoint(lat, lon, 'Your location');
      if (name !== 'Your location') onChange({ display_name: `Your location (${name})`, lat, lon });
    } catch (e) {
      setQuery('');
      setResolveError(e instanceof Error ? e.message : 'Could not get your location.');
    }
  };

  return (
    <div style={{ position: 'relative', display: 'flex', alignItems: 'center', gap: 10 }}>
      <span aria-hidden style={{ width: 14, display: 'flex', justifyContent: 'center' }}>
        {marker === 'origin'
          ? <span style={{ width: 12, height: 12, borderRadius: 99, border: '3px solid var(--text-primary)', background: '#fff' }} />
          : <MapPin size={16} color="#C5432E" fill="#C5432E" stroke="#8E2A1D" />}
      </span>
      <div style={{ flex: 1, display: 'flex', alignItems: 'center', background: 'var(--surface-raised)', border: '1px solid var(--border-default)', borderRadius: 10 }}>
        <input type="text" aria-label={label} value={query} onChange={handleInputChange} placeholder={placeholder}
          onFocus={() => setShowDropdown(true)} onBlur={() => window.setTimeout(() => setShowDropdown(false), 150)}
          style={{ flex: 1, background: 'transparent', border: 'none', color: 'var(--text-primary)', padding: '10px 12px', outline: 'none', fontSize: 'var(--text-sm)', minWidth: 0 }} />
        {query && (
          <button onClick={() => { setQuery(''); onChange(null); setResults([]); }} aria-label={`Clear ${label}`} style={{ padding: '0 10px', color: 'var(--text-muted)' }}>
            <X size={15} />
          </button>
        )}
      </div>

      {resolveError && !showDropdown && (
        <div role="alert" style={{ position: 'absolute', top: 'calc(100% + 2px)', left: 24, right: 0, zIndex: 20, fontSize: 'var(--text-xs)', lineHeight: 1.35, color: 'var(--high-risk)', background: 'var(--surface-raised)', padding: '4px 6px', borderRadius: 6 }}>{resolveError}</div>
      )}
      {showDropdown && (
        <div className="card" style={{ position: 'absolute', top: 'calc(100% + 6px)', left: 24, right: 0, zIndex: 30, maxHeight: 280, overflowY: 'auto', padding: 4, background: 'var(--surface-raised)' }}>
          <button onMouseDown={e => e.preventDefault()} onClick={handleUseCurrentLocation} disabled={geoLoading}
            style={{ width: '100%', padding: '9px 10px', display: 'flex', alignItems: 'center', gap: 10, color: 'var(--atmo-cyan)', textAlign: 'left', fontSize: 'var(--text-sm)', fontWeight: 600 }}>
            <LocateFixed size={16} /> {geoLoading ? 'Detecting…' : 'Your location'}
          </button>
          {isSearching ? (
            <div style={{ padding: '9px 10px', color: 'var(--text-muted)', fontSize: 'var(--text-sm)' }}>Searching Bengaluru…</div>
          ) : results.length === 0 && query.trim().length >= 2 && value?.display_name !== query ? (
            <div style={{ padding: '9px 10px', color: 'var(--text-muted)', fontSize: 'var(--text-sm)' }}>No match inside Bengaluru. Tip: click the map to drop a pin.</div>
          ) : (
            results.map((r, i) => (
              <button key={`${r.place_id ?? `${r.lat},${r.lon}`},${i}`} onMouseDown={e => e.preventDefault()} onClick={() => void handleSelect(r)}
                style={{ width: '100%', padding: '9px 10px', display: 'flex', alignItems: 'center', gap: 10, color: 'var(--text-primary)', textAlign: 'left' }}>
                {r.source === 'stations' ? <Radio size={15} color="var(--text-muted)" /> : <MapPin size={15} color="var(--text-muted)" />}
                {r.name && r.secondary ? (
                  <span style={{ display: 'flex', flexDirection: 'column', minWidth: 0 }}>
                    <span style={{ fontSize: 'var(--text-sm)', fontWeight: 600, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{r.name}</span>
                    <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{r.secondary}</span>
                  </span>
                ) : (
                  <span style={{ fontSize: 'var(--text-sm)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{r.display_name}</span>
                )}
              </button>
            ))
          )}
          {provider === 'google' && results.length > 0 && (
            <div style={{ padding: '6px 10px 4px', textAlign: 'right', fontSize: 11, color: 'var(--text-muted)' }}>powered by <b style={{ fontFamily: 'Arial, sans-serif', color: '#5F6368' }}>Google</b></div>
          )}
        </div>
      )}
    </div>
  );
}
