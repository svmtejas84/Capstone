import { ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { RouteResponse } from '../../api/client';
import { formatDistance, formatDose } from '../../lib/formatters';

interface RouteTradeoffChartProps {
  response: RouteResponse;
}

export function RouteTradeoffChart({ response }: RouteTradeoffChartProps) {
  const recommendedId = response.candidates.find(c => c.recommended)?.id;

  const data = response.candidates.map(c => ({
    id: c.id,
    distance: c.distance_m,
    dose: c.dose_ug,
    isRecommended: c.id === recommendedId,
    rank: c.preference_rank
  }));

  const CustomTooltip = ({ active, payload }: any) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      return (
        <div style={{ background: 'var(--surface-deep)', border: '1px solid var(--border-default)', padding: 'var(--sp-3)', fontSize: 'var(--text-xs)' }}>
          <div style={{ color: data.isRecommended ? 'var(--route-safe)' : 'var(--text-primary)', marginBottom: 'var(--sp-2)', fontWeight: 600 }}>
            {data.isRecommended ? 'Recommended Route' : `Alternative (Rank ${data.rank})`}
          </div>
          <div>Distance: {formatDistance(data.distance)}</div>
          <div>Dose: {formatDose(data.dose)}</div>
        </div>
      );
    }
    return null;
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-4)' }}>
      <div style={{ height: 400, width: '100%' }}>
        <ResponsiveContainer width="100%" height="100%">
          <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" vertical={false} />
            <XAxis 
              type="number" 
              dataKey="distance" 
              name="Distance" 
              tickFormatter={(val) => `${(val / 1000).toFixed(1)} km`}
              stroke="var(--text-muted)"
              tick={{ fill: 'var(--text-secondary)', fontSize: 12 }}
              domain={['dataMin - 500', 'dataMax + 500']}
            />
            <YAxis 
              type="number" 
              dataKey="dose" 
              name="Dose" 
              tickFormatter={(val) => `${val.toFixed(0)}`}
              stroke="var(--text-muted)"
              tick={{ fill: 'var(--text-secondary)', fontSize: 12 }}
              domain={['dataMin - 10', 'dataMax + 10']}
              label={{ value: 'Inhaled Dose (µg)', angle: -90, position: 'insideLeft', fill: 'var(--text-muted)', fontSize: 12 }}
            />
            <Tooltip content={<CustomTooltip />} cursor={{ strokeDasharray: '3 3' }} />
            <Scatter name="Routes" data={data}>
              {data.map((entry, index) => (
                <Cell 
                  key={`cell-${index}`} 
                  fill={entry.isRecommended ? 'var(--route-safe)' : 'var(--text-muted)'} 
                  r={entry.isRecommended ? 8 : 5}
                />
              ))}
            </Scatter>
          </ScatterChart>
        </ResponsiveContainer>
      </div>
      <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', textAlign: 'center' }}>
        Routes closer to the lower-left combine shorter distance with lower estimated dose.
      </p>
    </div>
  );
}
