import { pm25Color } from '../../lib/airQuality';

/** The route as a horizontal strip, each segment coloured by its PM2.5, in proportion to its share of the route's points. */
export function ExposureStrip({ values, height = 6 }: { values: number[]; height?: number }) {
  if (!values.length) return null;
  const runs: { color: string; n: number }[] = [];
  for (const v of values) {
    const c = pm25Color(v);
    if (runs.length && runs[runs.length - 1].color === c) runs[runs.length - 1].n += 1;
    else runs.push({ color: c, n: 1 });
  }
  return (
    <div style={{ display: 'flex', height, borderRadius: height, overflow: 'hidden', background: 'var(--border-subtle)' }}>
      {runs.map((r, i) => <div key={i} style={{ flex: r.n, background: r.color }} />)}
    </div>
  );
}
