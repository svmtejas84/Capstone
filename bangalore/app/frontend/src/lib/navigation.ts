/* ============================================================
   LIVE NAVIGATION GEOMETRY
   Snaps GPS fixes to the active route, measures progress and
   off-route distance, and derives turn instructions from the
   route's shape (the road graph carries no street names, so
   instructions are "Turn left in 120 m").
   ============================================================ */

export type LatLon = [number, number];

const R = 6371008.8;
const toRad = (d: number) => (d * Math.PI) / 180;
const toDeg = (r: number) => (r * 180) / Math.PI;

export function haversine(a: LatLon, b: LatLon): number {
  const dLat = toRad(b[0] - a[0]);
  const dLon = toRad(b[1] - a[1]);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(toRad(a[0])) * Math.cos(toRad(b[0])) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
}

export function bearing(a: LatLon, b: LatLon): number {
  const y = Math.sin(toRad(b[1] - a[1])) * Math.cos(toRad(b[0]));
  const x = Math.cos(toRad(a[0])) * Math.sin(toRad(b[0])) - Math.sin(toRad(a[0])) * Math.cos(toRad(b[0])) * Math.cos(toRad(b[1] - a[1]));
  return (toDeg(Math.atan2(y, x)) + 360) % 360;
}

/** Signed smallest difference b - a in degrees, in (-180, 180]. */
export function turnAngle(a: number, b: number): number {
  let d = (b - a + 540) % 360 - 180;
  if (d === -180) d = 180;
  return d;
}

export interface RouteGeometry {
  points: LatLon[];
  cum: number[];        // distance from start to each vertex (m)
  length: number;
  segConc: number[];    // PM2.5 per segment (ug/m3)
}

export function buildGeometry(points: LatLon[], segConc: number[] = []): RouteGeometry {
  const cum = [0];
  for (let i = 1; i < points.length; i++) cum.push(cum[i - 1] + haversine(points[i - 1], points[i]));
  return { points, cum, length: cum[cum.length - 1] || 0, segConc };
}

export interface Projection {
  segment: number;      // index of the segment the fix is on
  along: number;        // metres travelled along the route
  offRoute: number;     // metres from the route
  snapped: LatLon;
}

/** Project a fix onto the route, searching near the previous segment first. */
export function project(geom: RouteGeometry, pos: LatLon, hint = 0): Projection {
  const { points, cum } = geom;
  const cosLat = Math.cos(toRad(pos[0]));
  const mx = (p: LatLon) => toRad(p[1]) * R * cosLat;
  const my = (p: LatLon) => toRad(p[0]) * R;
  const px = mx(pos), py = my(pos);
  let best: Projection = { segment: 0, along: 0, offRoute: Infinity, snapped: points[0] };
  const scan = (from: number, to: number) => {
    for (let i = Math.max(0, from); i < Math.min(points.length - 1, to); i++) {
      const ax = mx(points[i]), ay = my(points[i]), bx = mx(points[i + 1]), by = my(points[i + 1]);
      const dx = bx - ax, dy = by - ay;
      const len2 = dx * dx + dy * dy;
      const t = len2 > 0 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / len2)) : 0;
      const sx = ax + t * dx, sy = ay + t * dy;
      const d = Math.hypot(px - sx, py - sy);
      if (d < best.offRoute) {
        const segLen = cum[i + 1] - cum[i];
        best = {
          segment: i, along: cum[i] + t * segLen, offRoute: d,
          snapped: [points[i][0] + t * (points[i + 1][0] - points[i][0]), points[i][1] + t * (points[i + 1][1] - points[i][1])],
        };
      }
    }
  };
  // Look a little behind and well ahead of where we were; fall back to the whole route.
  scan(hint - 5, hint + 80);
  if (best.offRoute > 60) scan(0, points.length);
  return best;
}

export type ManeuverType = 'straight' | 'slight-left' | 'left' | 'sharp-left' | 'slight-right' | 'right' | 'sharp-right' | 'u-turn' | 'arrive';

export interface Maneuver {
  at: number;           // metres from start
  type: ManeuverType;
  angle: number;
  point: LatLon;
}

function classify(angle: number): ManeuverType {
  const a = Math.abs(angle);
  if (a < 28) return 'straight';
  if (a > 160) return 'u-turn';
  const side = angle < 0 ? 'left' : 'right';
  if (a < 55) return `slight-${side}` as ManeuverType;
  if (a < 125) return side as ManeuverType;
  return `sharp-${side}` as ManeuverType;
}

/** Turns along the route. Bearings are measured over ~25 m either side of each vertex so short kinks don't count. */
export function maneuvers(geom: RouteGeometry): Maneuver[] {
  const { points, cum, length } = geom;
  const out: Maneuver[] = [];
  const pointAt = (d: number): LatLon => {
    const dd = Math.max(0, Math.min(length, d));
    let i = 0;
    while (i < cum.length - 2 && cum[i + 1] < dd) i++;
    const seg = cum[i + 1] - cum[i] || 1;
    const t = (dd - cum[i]) / seg;
    return [points[i][0] + t * (points[i + 1][0] - points[i][0]), points[i][1] + t * (points[i + 1][1] - points[i][1])];
  };
  for (let i = 1; i < points.length - 1; i++) {
    const at = cum[i];
    if (at < 15 || length - at < 15) continue;
    const before = bearing(pointAt(at - 25), points[i]);
    const after = bearing(points[i], pointAt(at + 25));
    const angle = turnAngle(before, after);
    const type = classify(angle);
    if (type === 'straight') continue;
    const prev = out[out.length - 1];
    if (prev && at - prev.at < 30) {  // merge a turn that is spread over several vertices
      if (Math.abs(angle) > Math.abs(prev.angle)) out[out.length - 1] = { at, type, angle, point: points[i] };
      continue;
    }
    out.push({ at, type, angle, point: points[i] });
  }
  out.push({ at: length, type: 'arrive', angle: 0, point: points[points.length - 1] });
  return out;
}

export function maneuverText(m: Maneuver): string {
  switch (m.type) {
    case 'slight-left': return 'Bear left';
    case 'slight-right': return 'Bear right';
    case 'left': return 'Turn left';
    case 'right': return 'Turn right';
    case 'sharp-left': return 'Sharp left';
    case 'sharp-right': return 'Sharp right';
    case 'u-turn': return 'Make a U-turn';
    case 'arrive': return 'Arrive at destination';
    default: return 'Continue';
  }
}

export function formatDistance(m: number): string {
  if (m >= 1000) return `${(m / 1000).toFixed(m >= 10_000 ? 0 : 1)} km`;
  if (m >= 100) return `${Math.round(m / 10) * 10} m`;
  return `${Math.max(0, Math.round(m / 5) * 5)} m`;
}

/** Concentration on the segment the user is on, and the worst stretch in the next `ahead` metres. */
export function airAhead(geom: RouteGeometry, along: number, ahead = 400): { now: number | null; peak: number | null; peakIn: number | null } {
  const { cum, segConc } = geom;
  if (!segConc.length) return { now: null, peak: null, peakIn: null };
  let i = 0;
  while (i < cum.length - 2 && cum[i + 1] < along) i++;
  const now = segConc[Math.min(i, segConc.length - 1)];
  let peak = now, peakIn = 0;
  for (let j = i; j < segConc.length && cum[j] < along + ahead; j++) {
    if (segConc[j] > peak) { peak = segConc[j]; peakIn = Math.max(0, cum[j] - along); }
  }
  return { now, peak, peakIn };
}
