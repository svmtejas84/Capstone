/* CPCB National AQI categories for PM2.5 (24-h, ug/m3). Used for every PM2.5 colour in the app. */

export interface AqBand { max: number; label: string; color: string; }

export const PM25_BANDS: AqBand[] = [
  { max: 30, label: 'Good', color: '#3B9C5A' },
  { max: 60, label: 'Satisfactory', color: '#9BBF3B' },
  { max: 90, label: 'Moderate', color: '#E5B52E' },
  { max: 120, label: 'Poor', color: '#E58A2E' },
  { max: 250, label: 'Very poor', color: '#D2452F' },
  { max: Infinity, label: 'Severe', color: '#8E2433' },
];

export function pm25Band(value: number): AqBand {
  return PM25_BANDS.find(b => value <= b.max) ?? PM25_BANDS[PM25_BANDS.length - 1];
}

export const pm25Color = (value: number) => pm25Band(value).color;

/** MapLibre step expression over a numeric property. */
export function pm25ColorExpression(property: string): unknown[] {
  return ['step', ['get', property],
    PM25_BANDS[0].color, 30, PM25_BANDS[1].color, 60, PM25_BANDS[2].color,
    90, PM25_BANDS[3].color, 120, PM25_BANDS[4].color, 250, PM25_BANDS[5].color];
}
