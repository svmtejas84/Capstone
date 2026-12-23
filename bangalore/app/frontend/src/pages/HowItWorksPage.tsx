import { useEffect, useState } from 'react';
import { ExposureModel } from '../api/client';

interface Meta {
  road_network: { nodes: number; arcs: number; source: string; one_way: string };
  exposure_model: ExposureModel;
  high_pm25_threshold: number;
}

const STEPS = [
  {
    title: '1 · Live air data',
    body: 'Every 15 minutes the backend pulls PM2.5 from CPCB/KSPCB ground monitors through OpenAQ v3 and WAQI (when their keys are set in bangalore/.env), CAMS model PM2.5 on a 3×3 grid over the city from Open-Meteo, and current wind, temperature and humidity from Open-Meteo. Each source’s status, point count and observation time is recorded and shown in the data panel. If every source fails, the last good snapshot is used and labelled “cached”; with no snapshot at all, the bundled research snapshot is used and labelled “offline”.',
  },
  {
    title: '2 · Street-level PM2.5',
    body: 'Readings are spread onto every one of the road graph’s directed segments by inverse-distance weighting (power 2, 500 m floor). Ground monitors carry full weight and CAMS grid points 0.15, so the model only fills gaps far from monitors. A near-road increment then raises busy roads above the urban background, diluted by wind: c = c_bg × (1 + r_class / (1 + 0.25 × wind)). The r_class values are modelling assumptions listed below, not fitted values.',
  },
  {
    title: '3 · Inhaled dose',
    body: 'Dose on a segment = PM2.5 × minute ventilation × time on the segment. Ventilation rates by mode come from shared/physics_config.py. Walkers and cyclists slow down and breathe harder on climbs (Tobler’s hiking function, ACSM VO₂ equations, a power balance for cycling) using SRTM elevation at every node. Motor vehicles use congested road-class speeds.',
  },
  {
    title: '4 · Candidate routes',
    body: 'SciPy’s compiled Dijkstra runs on the full 155k-node Bengaluru OSM drive graph: the lowest-dose path, the fastest path, and a balanced path that blends the two with the mode’s weight (walkers care most about dose, motorists least). Extra alternatives come from penalising segments already used. Pedestrians and cyclists are kept off motorways.',
  },
  {
    title: '5 · Recommendation and allocation',
    body: 'You rank the candidates by the matcher’s dose/distance score. Alone, you get your top-ranked route. With a simulated cohort on the Allocation page, every route and every shared road segment gets a road-class capacity, and the deferred-acceptance allocator (matcher/edge_capacity_da.py) assigns commuters, giving walkers and cyclists priority on clean corridors.',
  },
  {
    title: '6 · Audit',
    body: 'Each planned route is stored with a fingerprint of the air data it used, the time and the request, under the SHA-256 hash of that record. Verifying a hash re-computes it from the stored record, so an edited record shows as tampered, not just “found”.',
  },
];

export function HowItWorksPage() {
  const [meta, setMeta] = useState<Meta | null>(null);
  useEffect(() => { fetch('/api/meta').then(r => r.json()).then(setMeta).catch(() => {}); }, []);

  return (
    <div style={{ flex: 1, padding: '48px 0 72px' }}>
      <div className="container" style={{ maxWidth: 820 }}>
        <div className="uppercase-label" style={{ color: 'var(--accent)' }}>Methodology</div>
        <h1 style={{ fontSize: 'var(--text-4xl)', margin: '8px 0 12px' }}>How a cleaner route is found</h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-md)', marginBottom: 32, lineHeight: 1.6 }}>
          Everything on this page describes what the running backend actually does. The research ST-PIGNN forecaster is not used for live routing: it needs a 12-hour window of station features at every node, which a live feed of a few monitors cannot supply.
        </p>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {STEPS.map(s => (
            <section key={s.title} className="card" style={{ padding: '18px 20px' }}>
              <h2 style={{ fontSize: 'var(--text-lg)', marginBottom: 6 }}>{s.title}</h2>
              <p style={{ color: 'var(--text-secondary)', lineHeight: 1.65, fontSize: 'var(--text-sm)' }}>{s.body}</p>
            </section>
          ))}
        </div>

        {meta && (
          <section className="card" style={{ padding: '18px 20px', marginTop: 24 }}>
            <h2 style={{ fontSize: 'var(--text-lg)', marginBottom: 10 }}>Running configuration</h2>
            <div style={{ display: 'grid', gridTemplateColumns: 'auto 1fr', gap: '4px 16px', fontSize: 'var(--text-sm)' }}>
              <span style={{ color: 'var(--text-muted)' }}>Road graph</span><span>{meta.road_network.nodes.toLocaleString()} nodes · {meta.road_network.arcs.toLocaleString()} directed segments ({meta.road_network.source})</span>
              <span style={{ color: 'var(--text-muted)' }}>One-way rules</span><span>{meta.road_network.one_way}</span>
              <span style={{ color: 'var(--text-muted)' }}>Exposure model</span><span>{meta.exposure_model.name}</span>
              <span style={{ color: 'var(--text-muted)' }}>Inputs now</span><span>{meta.exposure_model.ground_points} ground points, {meta.exposure_model.model_points} model points; wind {meta.exposure_model.wind_speed_ms} m/s from {meta.exposure_model.wind_direction_deg}°</span>
              <span style={{ color: 'var(--text-muted)' }}>City median</span><span>{meta.exposure_model.city_median_ug_m3} µg/m³ PM2.5 across all segments</span>
              <span style={{ color: 'var(--text-muted)' }}>“High” threshold</span><span>{meta.high_pm25_threshold} µg/m³ (India NAAQS 24-hour PM2.5 limit)</span>
            </div>
            <h3 style={{ fontSize: 'var(--text-md)', margin: '16px 0 6px' }}>Near-road increment r_class</h3>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {Object.entries(meta.exposure_model.road_increment).sort((a, b) => b[1] - a[1]).map(([k, v]) => (
                <span key={k} className="pill">{k.replace('_', ' ')} {Math.round(v * 100)}%</span>
              ))}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
