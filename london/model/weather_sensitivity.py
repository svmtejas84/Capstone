#!/usr/bin/env python3
"""Protocol v3 weather sensitivity: how much do the 2025 results change with forecast weather?

The headline v3 test uses ERA5 reanalysis as weather input. This script compares,
for each frozen model, the 2025 MAE with ERA5 against the MAE with archived IFS
forecasts (model/forecast_weather.py), on identical (hour, station) pairs:

  difference = MAE(forecast weather) - MAE(ERA5), 5-seed ensembles,
  7-day block bootstrap CI and sign-flip p, Holm across the 5 horizons per model.

It also lists the primary comparison (blend vs the Bengaluru model) and each
model vs ridge under every weather source, read from comparisons_test*.json.
This is an addition to the ERA5 results, not a replacement: no model is refitted
and no setting is re-chosen.

Needs the rescoring outputs first (see logs/runs/v3_weather_rescore.log):
  LONDON_PROTOCOL=v3 LONDON_WEATHER=<name> score_test / baselines / lgbm / compare_v2 predict / analyze
Usage: LONDON_PROTOCOL=v3 python london/model/weather_sensitivity.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_v2  # noqa: E402
from analyze import holm, label, paired  # noqa: E402
from context import HORIZONS, PROTOCOL, RUNS, WEATHER  # noqa: E402

assert PROTOCOL == 'v3' and not WEATHER, 'run with LONDON_PROTOCOL=v3 and no LONDON_WEATHER'
SCENARIOS = {'era5': 'ERA5 reanalysis (headline)', 'ifs_stitched': 'latest IFS run (lead 0-6 h)',
             'ifs_day1': "previous day's IFS run (lead 24-30 h)"}
MODELS = {'ridge': 'ridge', 'v1': 'Bengaluru model', 'lgbm': 'LightGBM', 'attn': 'attention', 'blend': 'blend'}


def load(scenario, model, h):
    name = 'test' if scenario == 'era5' else f'test_{scenario}'
    compare_v2.tag = lambda split: name          # point the shared loaders at this scenario's files
    if model == 'ridge':
        e = compare_v2.ensemble('test', 'v1', h)  # for the scored pairs and truth
        return dict(t=e['t'], s=e['s'], y=e['y'], pred=compare_v2.ridge('test', h, e['t'], e['s']))
    return compare_v2.ensemble('test', model, h)


def main():
    out = dict(note='difference = MAE with forecast weather minus MAE with ERA5, 2025, frozen v3 models', mae={}, degradation={})
    for sc in SCENARIOS:
        out['mae'][sc] = {m: {} for m in MODELS}
    for m in MODELS:
        for sc in ('ifs_stitched', 'ifs_day1'):
            rows = []
            for h in HORIZONS:
                ref, alt = load('era5', m, h), load(sc, m, h)
                assert np.array_equal(ref['t'], alt['t']) and np.array_equal(ref['s'], alt['s']) and np.array_equal(ref['y'], alt['y'])
                r = paired(ref['t'], ref['y'], alt['pred'], ref['pred'])
                r.update(horizon=h, model=MODELS[m], weather=sc, pct=100*r['diff_mae']/r['mae_b'])
                rows.append(r)
                out['mae']['era5'][m][h] = r['mae_b']; out['mae'][sc][m][h] = r['mae_a']
            holm(rows)
            for r in rows:
                r['result'] = {'A better': 'forecast better', 'B better': 'ERA5 better'}.get(label(r), label(r))
            out['degradation'][f'{m}_{sc}'] = rows
    comps = {sc: json.loads((RUNS/f"comparisons_{'test' if sc == 'era5' else 'test_' + sc}.json").read_text()) for sc in SCENARIOS}
    out['comparisons'] = {sc: {fam: [{k: r[k] for k in ('horizon', 'diff_mae', 'ci_low', 'ci_high', 'p_holm', 'result')} for r in rows]
                               for fam, rows in c.items() if fam in ('blend_vs_v1 (primary)', 'v1_vs_ridge', 'blend_vs_ridge', 'lgbm_vs_v1', 'attn_vs_v1')}
                          for sc, c in comps.items()}
    (RUNS/'weather_sensitivity_test.json').write_text(json.dumps(out, indent=2) + '\n')

    L = ['# London v3: 2025 test with forecast weather instead of ERA5', '',
         'Addition to the headline 2025 results (`comparisons_test.md`), which use ERA5 reanalysis. Same frozen models, '
         'same scored pairs; only the six weather inputs change (archived ECMWF IFS 0.25° via Open-Meteo, '
         'per-station mean offset vs ERA5 removed using 2024 data). See `model/forecast_weather.py`.', '',
         '## MAE (µg/m³) by weather source', '', '| Model | Weather | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |',
         '|---|---|' + '---:|'*len(HORIZONS)]
    for m in MODELS:
        for sc in SCENARIOS:
            L.append(f'| {MODELS[m]} | {SCENARIOS[sc]} | ' + ' | '.join(f"{out['mae'][sc][m][h]:.3f}" for h in HORIZONS) + ' |')
    L += ['', '## Change vs ERA5 (forecast minus ERA5; positive = worse with forecasts)', '',
          'Paired on identical pairs; 7-day block bootstrap CI; sign-flip p, Holm across horizons per model and weather source.', '',
          '| Model | Weather | h | Δ MAE | % | 95% CI | Holm p | Result |', '|---|---|---:|---:|---:|---|---:|---|']
    for rows in out['degradation'].values():
        for r in rows:
            L.append(f"| {r['model']} | {r['weather']} | {r['horizon']} | {r['diff_mae']:+.3f} | {r['pct']:+.1f}% | "
                     f"[{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] | {r['p_holm']:.4f} | {r['result']} |")
    L += ['', '## Do the 2025 conclusions hold with forecast weather?', '',
          'A minus B in MAE (µg/m³); each weather source is its own Holm family, as in the headline table.', '',
          '| Comparison | Weather | ' + ' | '.join(f'{h} h' for h in HORIZONS) + ' |', '|---|---|' + '---|'*len(HORIZONS)]
    for fam in ('blend_vs_v1 (primary)', 'v1_vs_ridge', 'blend_vs_ridge', 'lgbm_vs_v1', 'attn_vs_v1'):
        for sc in SCENARIOS:
            rows = out['comparisons'][sc][fam]
            L.append(f'| {fam} | {sc} | ' + ' | '.join(f"{r['diff_mae']:+.3f} ({r['result']})" for r in rows) + ' |')
    (RUNS/'weather_sensitivity_test.md').write_text('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
