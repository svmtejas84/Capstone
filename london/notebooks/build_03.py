#!/usr/bin/env python3
"""Builds 03_london_all_data.ipynb. Edit here, then run: python london/notebooks/build_03.py"""
from pathlib import Path

import nbformat as nbf

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = []
add = cells.append

add(md(r"""# London 03: all the data, every model, one clean test on 2025

**Where we are.** Notebook 01 answered the main question cleanly: the Bengaluru model works with rich data (it beats the best simple baseline on 2024 at every horizon), but its graph, daily-lag input and wind penalty add nothing. Notebook 02 found that LightGBM and an attention model beat it at 1–6 h, but only **post-test**, because they were built after 2024 had been scored.

**What this notebook does.** It reruns everything on **more stations and more years** and keeps one year, **2025**, that no model or person has looked at:
* **Data:** every LAQN site with PM2.5 observed since 2021 (71 sites); the model network is every site with at least 25% valid hours in training.
* **Split:** train 2021–2023, choose every setting on 2024, test once on 2025.
* **Models:** baselines, the Bengaluru model with its full RQ1–RQ3 controls, LightGBM, attention with its self-only control, and a **blend** of LightGBM and attention weighted on 2024.
* **The question fixed in advance:** does the blend beat the Bengaluru model on 2025? Also: does the Bengaluru model still beat the best simple baseline?

Plan: [`docs/LONDON_PROTOCOL_V3.md`](../docs/LONDON_PROTOCOL_V3.md). Running record: [`logs/EXPERIMENT_LOG.md`](../logs/EXPERIMENT_LOG.md). How each model works inside: notebooks 01 (Bengaluru model) and 02 (LightGBM, attention).

| Section | What it covers |
|---|---|
| 1 | The station universe and the network rule |
| 2 | The v3 arrays, split and the 2025 lock |
| 3 | What is trained, and the blend |
| 4 | Watch training live |
| 5 | Validation (2024) results |
| 6 | Selection, then the one 2025 score |
| 7 | Addition: the 2025 test with forecast weather instead of ERA5 |
| 8 | Explainability: what the final models rely on (London and Bengaluru) |"""))

add(md("""### Setup
`LONDON_PROTOCOL=v3` must be set **before** the model code is imported: it points every script at the v3 arrays, folders and lock. The same code runs v1 when the variable is absent."""))
add(code("""import os, sys, json, inspect
os.environ['LONDON_PROTOCOL'] = 'v3'
from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from IPython.display import Markdown, display
LONDON = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd() / 'london'
sys.path[:0] = [str(LONDON/'model'), str(LONDON.parent/'bangalore'), str(LONDON/'.deps')]
import context, monitor, monitor_v2, compare_v2, select_network_v3
assert context.PROTOCOL == 'v3', 'restart the kernel: model code was imported before the variable was set'
R3 = LONDON/'results/protocol_v3'; DATA3 = LONDON/'data/processed/model/protocol_v3'
print('protocol', context.PROTOCOL, '| arrays', context.ARR.name, '| results', R3)"""))

add(md(r"""## 1. The station universe and the network rule

**How.** The LAQN archive inventory lists 71 sites with PM2.5 observed in 2021 or later (v1 used 21). `select_network_v3.py` reads **only the valid-hour flags** (never a concentration) and applies rules written in the plan before it ran:
* **Network (model input):** at least 25% valid ratified PM2.5 hours in 2021–2023. A site that opened in 2025 has no training history; feeding it in would show the models inputs they never learned to use.
* **Scored on 2024 / 2025:** in the network and at least 50% valid hours in that year (the v1 rule, applied per year).
* Exact-coordinate aliases keep the better-covered site.

**Why.** More stations give the spatial models more to work with and keep the network dense in 2025, when several of the v1 sites (Southwark, Lewisham, Croydon) closed in spring 2025."""))
add(code("""print(inspect.getsource(select_network_v3.main))"""))
add(code("""allsites = pd.read_csv(R3/'network_all_sites.csv')
net = pd.read_csv(R3/'network.csv')
print(f"{len(allsites)} sites in the universe, {len(net)} in the network, "
      f"{int(net.scored_validation.sum())} scored on 2024, {int(net.scored_test.sum())} scored on 2025")
allsites.sort_values('valid_share_train', ascending=False)[['site_code', 'site_name', 'site_type', 'valid_share_train',
    'valid_share_validation', 'valid_share_test', 'in_network', 'scored_validation', 'scored_test']].round(2)"""))
add(code("""fig, ax = plt.subplots(figsize=(8, 6))
out = allsites[~allsites.in_network]
ax.scatter(out.longitude, out.latitude, c='lightgrey', s=25, label='not in network (<25% train coverage)')
for flag, colour, label in [(False, 'tab:orange', 'network, not scored on 2025'), (True, 'tab:blue', 'network, scored on 2025')]:
    g = net[net.scored_test == flag]; ax.scatter(g.longitude, g.latitude, c=colour, s=40, label=label)
for r in net.itertuples(): ax.text(r.longitude, r.latitude, ' ' + r.site_code, fontsize=7)
ax.set_title('London PM2.5 sites, protocol v3'); ax.legend(fontsize=8); plt.show()"""))

add(md(r"""## 2. The v3 arrays, split and the 2025 lock

**How.** `build_arrays.py` (same code as v1, switched by `LONDON_PROTOCOL`) builds `features[hour, station, channel]` for 2021–2025. Channels, causal one-hour lag of pollutant inputs, anchor and ERA5 weather are exactly as in v1. **All scaling statistics come from 2021–2023 only.**

**Split:** train 2021–2023, validate 2024, test 2025, 24 h embargo at each boundary. The scored stations per period are stored in the fit file and applied in `context.py`, so every model is scored on exactly the same (hour, station) pairs.

**The lock.** `batches('test')`, `baselines.py --split test`, `lgbm.py --split test` and `compare_v2.py ... --split test` all refuse to run until `results/protocol_v3/VALIDATION_SELECTION.json` exists. That file is committed and pushed before 2025 is read."""))
add(code("""fit = json.loads(context.FIT.read_text())
summary = json.loads((R3/'arrays_summary.json').read_text())
print('array shape [hours, stations, channels]:', summary['shape'], '| SHA-256', fit['arrays_sha256'][:16], '...')
print('periods:', {k: f"{a[:10]} to {b[:10]}" for k, (a, b) in fit['periods'].items()})
ctx = context.LondonContext(6, 'original', device='cpu')
print('scored hours at 6 h:', {k: len(v) for k, v in ctx.hours.items()}, '| graph arcs:', ctx.edge_np.shape[1])
try: next(ctx.batches('test'))
except PermissionError as e: print('2025 lock:', e)"""))

add(md(r"""## 3. What is trained, and the blend

| Group | What | Where |
|---|---|---|
| Baselines | persistence, same-hour-yesterday, climatology, station mean, ridge | `baselines.py`, CPU |
| Bengaluru model | LR selection; original / self-loop / rewired graphs (RQ1); lag24 and crosses (RQ2); 6 penalty families × 3 λ at 6 h (RQ3); 5 seeds | `train.py`, GPU, about 220 fits |
| LightGBM | objective × leaves chosen on 2024; 5 seeds | `lgbm.py`, CPU |
| Attention | lookback × LR chosen on 2024; 5 seeds; self-only control | `train_v2.py`, GPU, 75 fits |
| Blend | `w · LightGBM + (1 − w) · attention`, w ∈ {0, 0.1, …, 1} per horizon, chosen on 2024 | `compare_v2.blend_weights` |

**Why a blend.** LightGBM was better at 6 h and attention at 1 h in notebook 02. Their errors differ, so a weighted mean is the most likely best forecast. It is named now, before 2025 is opened, because a model added after seeing the test year would not be a clean result.

`run_v3.sh` runs the whole chain restart-safely: GPU stages one after another, CPU jobs alongside, then validation predictions and comparisons. It stops before the 2025 unlock."""))
add(code("""print(inspect.getsource(compare_v2.blend_weights))
print(open(LONDON/'model/run_v3.sh').read())"""))

add(md(r"""## 4. Watch training live

Both viewers are read-only; training runs in the background and keeps going if you close the notebook. Press stop (■) to stop watching. Logs: `logs/runs/protocol_v3_*.log`."""))
add(code("""print('Bengaluru-model stages:'); monitor.watch(refresh=15, stop_when_idle=True)"""))
add(code("""print('LightGBM and attention:'); monitor_v2.watch(refresh=15)"""))

add(md(r"""## 5. Validation (2024) results

`analysis_*` holds the Bengaluru-model verdict and RQ1–RQ3 (same code as notebook 01); `comparisons_*` holds the blend, LightGBM and attention comparisons (same code as notebook 02). These choose settings, so they are optimistic for every model. They are shown so you can follow the campaign; the answer comes from 2025."""))
add(code("""p = R3/'baselines_validation.json'
if p.exists():
    b = pd.DataFrame(json.loads(p.read_text())); display(b.pivot(index='method', columns='horizon_hours', values='mae').round(3))
else: print('baselines not run yet')
display(monitor.summary())"""))
add(code("""for name in ('analysis_validation.md', 'comparisons_validation.md'):
    p = R3/name
    display(Markdown(p.read_text()) if p.exists() else f'{name}: not yet')"""))

add(md(r"""## 6. Selection, then the one 2025 score

1. `LONDON_PROTOCOL=v3 python london/model/compare_v2.py select --write` writes one selection file with every choice: learning rates, λ per penalty family, best baseline per horizon, LightGBM settings and model hashes, attention settings and checkpoint hashes, blend weights and the scored 2025 stations. It is committed and pushed.
2. Then, once: `score_test.py`, `baselines.py --split test`, `lgbm.py --split test`, `compare_v2.py predict --split test`, `analyze.py --split test`, `compare_v2.py analyze --split test`.

The results appear below when they exist."""))
add(code("""for name in ('VALIDATION_SELECTION.json', 'comparisons_test.md', 'analysis_test.md'):
    p = R3/name
    if not p.exists(): print(name, 'not yet'); continue
    if name.endswith('.md'): display(Markdown(p.read_text()))
    else:
        sel = json.loads(p.read_text()); print('selection written', sel['written_utc'], '| blend weights (LightGBM share):',
                                                {h: v['lgbm_weight'] for h, v in sel['blend'].items()})
"""))

add(md(r"""## 7. Addition: 2025 with forecast weather instead of ERA5

**Why.** Every model above was trained and tested with ERA5 reanalysis as its weather input. ERA5 is a best estimate made with hindsight and is published about five days late, so a live forecaster would have weather *forecasts* instead. This section asks how much of the 2025 result survives that swap. It is an **addition**: the ERA5 numbers in section 6 stay the headline.

**How.** `model/forecast_weather.py` downloads archived ECMWF IFS 0.25° forecasts for 2024–25 from Open-Meteo (CC BY 4.0) on the same 12 grid points and interpolates them to each station exactly as ERA5 was (bilinear, wind as u/v components). Two versions:
* `ifs_stitched`: each hour from the **latest** IFS run (lead 0 to about 6 h), the closest thing to a live analysis;
* `ifs_day1`: each hour from **the previous day's** run (lead 24 to about 30 h), a conservative case.

Each station's mean IFS-minus-ERA5 offset on March–December 2024 is removed (not for precipitation). An operator could do this before 2025; it matters mostly for surface pressure, which Open-Meteo reports at its own terrain height. Only the six weather channels change. The **frozen** v3 models are rescored on the same 2025 pairs with `LONDON_WEATHER=<name>`; nothing is refitted or re-chosen. Every output gets the weather name in its file name, so the ERA5 results are never overwritten. `model/weather_sensitivity.py` then compares each model with forecast weather against itself with ERA5 (paired, block bootstrap, Holm across horizons).

**What it found (run 2026-12-07).** Forecast weather costs every model **at most about 1%** of MAE (largest: the Bengaluru model at 6 h, +0.047 µg/m³, +1.3%), and most horizons are statistically indistinguishable from ERA5. Yesterday's forecast is no worse than the latest run. Every 2025 conclusion holds: the blend still beats the Bengaluru model at all five horizons under both forecasts (−0.14 to −0.21 µg/m³, Holm p = 0.0005), and the Bengaluru model still beats ridge at 1–12 h. The one label that moves is attention vs the Bengaluru model at 24 h (from just significant to inconclusive). The reason the gap is so small: these models lean on recent PM2.5, so weather is a minor input over 1–24 h."""))
add(code("""for name in ('ifs_stitched', 'ifs_day1'):
    p = DATA3/f'london_v3_weather_{name}.json'
    if p.exists():
        m = json.loads(p.read_text()); print(name, '| source', m['source'], '| sha256', m['sha256'][:16], '| all 2025 hours replaced:', m['all_2025_hours_replaced'])
p = R3/'weather_sensitivity_test.md'
display(Markdown(p.read_text()) if p.exists() else 'weather sensitivity not run yet')"""))

add(md(r"""## 8. Explainability: what do the final models rely on?

**Why.** An accurate forecaster is more useful, and more trustworthy, when we can say *which inputs drive its forecasts*. Earlier Captum work in Bengaluru covered only old checkpoints and a handful of examples, so the final models had no explanation. This section adds one for every final model, on held-out test data, with two independent measures so that each checks the other.

**How** (`model/explain_core.py`, drivers `model/explain_v3.py` for London and `bangalore/scripts/explain_v5_final.py` for Bengaluru):
* **Integrated Gradients** (Captum) for the neural models. For one forecast at one station, IG integrates the gradient along a straight path from a *baseline* input (the average training window) to the real input. Each input cell (hour in the lookback × station × channel) receives a share of the difference between the two forecasts, and the shares add up exactly to that difference (*completeness*, which we check and report). We then sum the absolute shares by input group, by how long ago the input was, and by station (the forecast station itself, its 4 nearest neighbours, all others).
* **TreeSHAP** for LightGBM: exact Shapley values for tree ensembles (LightGBM `pred_contrib`), summed by the same input groups.
* **Permutation importance** for all three as a faithfulness check, in µg/m³: replace one input group with the same group from other, random issue hours, rerun the 5-seed ensemble and record how much the MAE rises. If IG or SHAP call a group important, removing it should hurt. A separate test keeps each forecast station's own inputs and swaps every other station's inputs.

Same 2025 sample of 384 issue hours for every London model, 5 seeds each; 384 test issue hours for Bengaluru. These measures describe the trained models, not the atmosphere: they are not causal.

**A finding that explains RQ1.** The Bengaluru model's GINEConv layers receive the raw distance in **metres** as the edge feature. Inside each message the edge term is thousands of times larger than the neighbour's own embedding, so the message hardly depends on what the neighbour measured; LayerNorm then scales it away. The station's own inputs reach the output through the residual path. That is why IG puts about 100% of the attribution on the station itself, why swapping all other stations' inputs changes nothing, and why the real graph never beat a randomly rewired one in either city."""))
add(code("""for p in (R3/'explainability.md', LONDON.parent/'bangalore/results/explainability_v5_final/explainability.md'):
    display(Markdown(p.read_text()) if p.exists() else f'{p.name}: not run yet')"""))

add(md(r"""## 9. Terrain: do real hills and valleys change the forecasts?

**Why.** Until now elevation entered the models only as one fixed number per station (and London's came from a surface model that includes buildings). Nothing used terrain *between* stations, where it matters physically: air pushed uphill is slowed and lifted, air drains downhill at night, and a ridge blocks exchange between two stations.

**How** (`model/terrain.py`, `terrain_models.py`, `train_terrain.py`, `lgbm_terrain.py`, `compare_terrain.py`; full write-up `docs/TERRAIN_STUDY.md`):
* Bare-earth ground (buildings filtered out of the Copernicus DSM) gives each station its ground height and valley/hill position (TPI), and each station pair its height difference, slope and the highest ridge in between.
* Every final model gets these as inputs that change every hour with the wind (*wind × grade*: positive = air pushed uphill). ST-PIGNN through its graph edges, attention through an extra attention bias, LightGBM through upwind features.
* Each terrain model is compared with the same model given **no terrain**, and with **shuffled terrain** (real values on the wrong stations). Only beating shuffled terrain shows that the real terrain matters.

**What it found.** Real terrain never beats shuffled terrain, in any model, at any horizon, in London or Bengaluru. The final models stay as they are. Scaling the ST-PIGNN edge input properly (km plus hourly wind) does help at 1–3 h (−0.08 µg/m³ at 1 h, replicated on 2025), which repairs the graph problem found in section 8. Terrain does matter for routing: in Bengaluru a flat-ground dose model under-counts what walkers and cyclists inhale by 12–14%."""))
add(code("""for p in (R3/'terrain_validation.md', R3/'terrain_test.md', LONDON.parent/'bangalore/final_blr_results/terrain_v6/TERRAIN_RESULTS.md',
          LONDON.parent/'bangalore/results/terrain_routing_effect.md'):
    display(Markdown(p.read_text()) if p.exists() else f'{p.name}: not run yet')"""))

nb = nbf.v4.new_notebook(cells=cells, metadata={'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'}})
out = Path(__file__).resolve().parent/'03_london_all_data.ipynb'
nbf.write(nb, out)
print('wrote', out)
