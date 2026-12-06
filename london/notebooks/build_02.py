#!/usr/bin/env python3
"""Builds 02_london_stronger_candidates.ipynb. Edit here, then run: python london/notebooks/build_02.py"""
from pathlib import Path

import nbformat as nbf

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = []
add = cells.append

add(md(r"""# London 02: can a stronger model beat the Bengaluru model?

Notebook 01 showed that the Bengaluru GINEConv-GRU (the **v1 model**) beats ridge on 2024 at every horizon, but that its graph, its daily-lag input and its wind penalty add nothing measurable. Its advantage comes from being a nonlinear model of recent pollution and weather. That raises the obvious next question: **if a model is built to use that information better, how much more can it get?**

Two candidates, both explained and shown below with their code:

* **C1 LightGBM**: gradient-boosted trees on explicit lag, rolling and weather features. If the v1 model's edge is just "nonlinear use of lags and weather", trees should match or beat it.
* **C2 attention**: a GRU per station followed by attention **across all 21 stations**, with a 24 or 48 h lookback. Instead of being handed a fixed 4-nearest-neighbour graph, the model learns which stations to listen to. A **self-only** copy of the same network is the control that tells us whether other stations help at all.

**An honesty rule that shapes everything here.** 2024 was scored once under protocol v1, and these candidates were designed *after* seeing that result. So any 2024 number for them is labelled **post-test** (supporting evidence only). All choices are made on 2023 validation, written to `results/protocol_v2/VALIDATION_SELECTION.json` before 2024 is read, and the clean check is **2025**, which no model has seen. Full plan: [`docs/LONDON_PROTOCOL_V2.md`](../docs/LONDON_PROTOCOL_V2.md). Running record: [`logs/EXPERIMENT_LOG.md`](../logs/EXPERIMENT_LOG.md).

| Section | What it covers |
|---|---|
| 1 | What v1 found on 2024 (the bar to beat) |
| 2 | C1 LightGBM: features, target, selection |
| 3 | C2 attention: architecture, why, the control |
| 4 | Start and watch training live |
| 5 | Selection results on 2023 validation |
| 6 | Comparisons on 2023 validation |
| 7 | Inside the models: feature importance and attention maps |
| 8 | Next: selection file, post-test 2024, clean 2025 |"""))

add(md("""### Setup
Same paths as notebook 01. `lgbm`, `attention`, `train_v2` and `compare_v2` are the v2 code; `monitor_v2` is a read-only viewer."""))
add(code("""import sys, json, inspect
from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt, torch
from IPython.display import Markdown, display
LONDON = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd() / 'london'
sys.path[:0] = [str(LONDON/'model'), str(LONDON.parent/'bangalore'), str(LONDON/'.deps')]
import context, lgbm, attention, train_v2, compare_v2, monitor_v2
R1, R2 = LONDON/'results/protocol_v1', LONDON/'results/protocol_v2'
print('London folder:', LONDON)"""))

add(md(r"""## 1. The bar to beat: v1 on 2024

The v1 5-seed ensemble against ridge, scored once on 2024 (from `results/protocol_v1/analysis_test.json`). A candidate is interesting only if it does clearly better than the **v1 model**, not just better than ridge."""))
add(code("""a1 = json.loads((R1/'analysis_test.json').read_text())
pd.DataFrame(a1['verdict'])[['horizon', 'mae_a', 'mae_b', 'diff_mae', 'ci_low', 'ci_high', 'verdict']].rename(
    columns={'mae_a': 'v1 MAE', 'mae_b': 'ridge MAE'}).round(3)"""))

add(md(r"""## 2. C1 LightGBM

**How the rows are built** (`lgbm.tabular`, printed below). Each scored (target hour T, station) pair becomes one row, built only from array rows up to the issue hour c = T − h. Pollutant rows already hold the previous hour's measurement, so the newest PM2.5 used is from c − 1, exactly as for the neural models.

* the 16 v1 channels at the issue hour, and the anchor (last observed PM2.5)
* PM2.5 at lags 0–23 h; PM10 and NO2 at lags 0, 1, 2, 3, 6, 12, 23 h
* PM2.5 mean, SD, min, max and count over the last 6 and 24 h, and the 3-hour change
* PM2.5 at T − 24 and T − 48 when that hour was already measured at issue time (T − 24 is unavailable at h = 24, and is checked to be all-missing there)
* the network median at lags 0, 1, 3, the station minus the network, and the mean of the 4 nearest neighbours
* 6-hour mean of each ERA5 weather variable; target hour, weekday and day of year; issue hour; station ID

Missing measurements stay **NaN**. LightGBM learns which branch to send them down, so nothing is filled in from the future or from other stations.

**Target.** The change in standardised log PM2.5 from the anchor, the same quantity the neural models predict. A separate model per horizon.

**Selection (2023 validation only).** Objective L2 or L1 (both on the log residual) × 31 or 127 leaves, at seed 11. The number of trees is set by early stopping on validation MAE in µg/m³ (patience 200, at most 4,000 trees), which is the tree version of the neural models' best-epoch rule. Then 5 seeds of the chosen setting; seeds change row and feature sampling, and the 5 models are averaged like the neural ensembles.

**Why.** Boosted trees are the standard strong baseline for tabular forecasting. They capture nonlinear effects and interactions (for example, wind direction × station) without any architecture choices, so they test whether a neural network is needed at all."""))
add(code("""print(inspect.getsource(lgbm.tabular))"""))
add(code("""d6 = lgbm.Data(6, splits=('validation',))
row = pd.Series(d6.x['validation'][1000], index=d6.names)
t, s = d6.pairs['validation'][0][1000], d6.pairs['validation'][1][1000]
print(f'one validation row at h = 6: target hour {d6.ctx.times[t]}, station {d6.ctx.station_ids[s]}, '
      f'issued {d6.ctx.times[t-6]}, truth {d6.truth["validation"][1000]:.1f} µg/m³')
print(len(d6.names), 'features; share missing over validation:')
pd.DataFrame({'value': row.round(3), 'missing share': np.isnan(d6.x['validation']).mean(0).round(3)}).T"""))

add(md(r"""## 3. C2 attention over all stations

**How** (`attention.STAttention`, printed below), for one forecast:
1. Each station's last **L hours** (L = 24 or 48, versus 12 in v1) of the same 21 channels are projected to 64 numbers, plus a learned **station embedding** so the network knows which station is which.
2. A **GRU shared by all stations** reads the window hour by hour; its last state summarises each station's recent history.
3. **Two transformer layers** let every station attend to all 21 stations (4 heads). Attention weights depend on the current situation, so the model can, for example, listen to upwind stations when the wind blows one way and to others when it turns. v1 instead had a fixed graph to the 4 nearest stations.
4. A small head predicts the change from the anchor. Its last layer starts at **zero**, so an untrained model is exactly persistence and every improvement has to be learned.

**Training** is v1's `train.train_cell` unchanged: AdamW, weight decay 0.01, clipping 0.3, batch 512, up to 30 epochs, best validation epoch from epoch 10, patience 5. Any difference from v1 therefore comes from the model, not the training recipe.

**Selection.** Seed 11, lookback {24, 48} × learning rate {3e-4, 1e-3, 3e-3} per horizon (30 fits), then 4 more seeds of the chosen setting (20 fits).

**The control.** The same network at the same settings, but each station may only attend to itself (25 fits). `attn` vs `attn_self` answers the v1 RQ1 question again, now with a model that chooses its own neighbours."""))
add(code("""print(inspect.getsource(attention.STAttention))"""))
add(code("""actx = attention.AttentionContext(6, 24, device='cpu')
m = actx.make()
print('parameters:', sum(p.numel() for p in m.parameters()), '(v1 model: 43,585)')
idx, x, y, valid, anchor, _ = next(actx.batches('validation'))
print('one batch:', tuple(x.shape), '[forecasts, lookback hours, stations, channels]')
z = actx.forward(m, x, anchor)
print('untrained model equals persistence:', bool(torch.allclose(z, (torch.log1p(anchor.clamp_min(0)) - actx.mu)/actx.sd)))
try: next(actx.batches('test'))
except PermissionError as e: print('v2 test lock:', e)"""))

add(md(r"""## 4. Start and watch training live

* **LightGBM** runs on the CPU: `python -u london/model/lgbm.py --stage all`, log `logs/runs/protocol_v2_lgbm.log`. Restart-safe: finished settings and seeds are skipped.
* **Attention** runs on the shared V100: `monitor_v2.launch_attn()` starts `train_v2.py --stage all` in the background (log `logs/runs/protocol_v2_attn.log`). It survives closing the notebook, a file lock stops a second copy, and every epoch is checkpointed. Each fit takes 25–45 s.

`monitor_v2.watch()` shows progress bars for both and the validation curve of the attention fit in progress. Press stop (■) to stop watching; training keeps going."""))
add(code("""# monitor_v2.launch_attn()   # uncomment to start the attention campaign (needs the GPU)
monitor_v2.running()"""))
add(code("""monitor_v2.watch(refresh=10)"""))

add(md(r"""## 5. Selection results on 2023 validation

LightGBM: validation MAE for each setting at seed 11 (the lowest per horizon is chosen; ties go to fewer leaves), then the 5 seeds of the chosen setting."""))
add(code("""lg = monitor_v2.lgbm_done()
if lg['grid'].empty: print('LightGBM grid not started')
else: display(lg['grid'].pivot_table(index=['objective', 'num_leaves'], columns='horizon_hours', values='validation_mae').round(3))
if not lg['seeds'].empty:
    display(lg['seeds'].pivot_table(index='seed', columns='horizon_hours', values='validation_mae').round(3))"""))
add(code("""ad = monitor_v2.attn_done()
if ad.empty: print('attention not started')
else:
    g = ad[ad.stage == 'grid']
    display(g.pivot_table(index=['lookback', 'learning_rate'], columns='horizon_hours', values='validation_mae').round(3))
    if train_v2.GRID_FILE.exists(): print('chosen per horizon:', json.loads(train_v2.GRID_FILE.read_text())['selected'])
    display(ad.groupby(['stage', 'horizon_hours']).validation_mae.agg(['mean', 'std', 'count']).round(3))"""))
add(code("""# Validation curves of the attention grid at 6 h: how fast each setting learns and when it starts to overfit
fig, ax = plt.subplots(figsize=(8, 3.5))
for p in sorted((train_v2.TRAIN2/'grid').glob('h6_*/epochs.json')):
    h = json.loads(p.read_text()); ax.plot([e['epoch'] for e in h], [e['validation_mae'] for e in h], marker='.', label=p.parent.name[3:])
v1 = json.loads((LONDON/'data/processed/model/protocol_v1/training/graph/h6_seed11_original/epochs.json').read_text())
ax.plot([e['epoch'] for e in v1], [e['validation_mae'] for e in v1], 'k--', label='v1 model, seed 11')
ax.axvline(9.5, color='grey', ls=':'); ax.set_xlabel('epoch'); ax.set_ylabel('validation MAE (µg/m³)'); ax.legend(fontsize=7, ncol=2); plt.show()"""))

add(md(r"""## 6. Comparisons on 2023 validation

`compare_v2.py predict` writes 5-seed attention predictions; `compare_v2.py analyze` compares 5-seed ensembles on identical pairs with the v1 bootstrap code (7-day blocks, Holm per family).

**Read with care:** validation also chose every model's settings and stopping point (v1's too), so these numbers flatter every model. They decide which candidates go forward. The cell below runs only once both candidates have finished."""))
add(code("""ready = (R2/'lgbm_seeds.json').exists() and len(json.loads((R2/'lgbm_seeds.json').read_text())) == 25 and \\
        monitor_v2.counts()['attn self'] == 25
if ready:
    compare_v2.predict('validation'); compare_v2.analyze('validation')
if (R2/'analysis_validation.md').exists(): display(Markdown((R2/'analysis_validation.md').read_text()))
else: print('waiting for training to finish')"""))

add(md(r"""## 7. Inside the models

**LightGBM feature importance** (total gain, mean over the 5 seeds) shows what the trees rely on at each horizon. **Attention maps** show, averaged over 2023 validation forecasts, how much each receiving station (row) attends to each station (column) in the first spatial layer of the seed-11 model. A strong diagonal means stations mostly listen to themselves; off-diagonal structure is learned spatial dependence."""))
add(code("""if not lg['seeds'].empty:
    imp = pd.DataFrame([dict(h=r['horizon_hours'], **r['top_features_gain']) for _, r in lg['seeds'].iterrows()]).groupby('h').mean().T
    imp = (imp / imp.sum()).fillna(0)
    display((100*imp.loc[imp.max(1).sort_values(ascending=False).index[:15]]).round(1).rename_axis('share of gain, %'))"""))
add(code("""if train_v2.GRID_FILE.exists():
    h = 6; sel = train_v2.chosen()[h]
    cell = train_v2.TRAIN2/'grid'/train_v2.cell_name(h, sel['lookback'], sel['learning_rate'], 11)
    ctx_a = attention.AttentionContext(h, sel['lookback'])
    net = ctx_a.make(); net.load_state_dict(torch.load(cell/'best.pt', map_location=ctx_a.device, weights_only=False)['state_dict']); net.eval()
    W = torch.stack([net.attention_weights(x).mean(0) for _, x, *_ in ctx_a.batches('validation')]).mean(0).cpu().numpy()
    fig, ax = plt.subplots(figsize=(6.5, 5.5)); im = ax.imshow(W, cmap='viridis')
    ax.set_xticks(range(ctx_a.n), ctx_a.station_ids, rotation=90, fontsize=7); ax.set_yticks(range(ctx_a.n), ctx_a.station_ids, fontsize=7)
    ax.set_xlabel('attended station'); ax.set_ylabel('receiving station'); ax.set_title(f'Mean attention, layer 1, {h} h'); fig.colorbar(im); plt.show()
    dist = np.linalg.norm(ctx_a.xy[:, None] - ctx_a.xy[None], axis=-1)/1000; off = ~np.eye(ctx_a.n, dtype=bool)
    print('self-attention share:', round(float(np.trace(W))/ctx_a.n, 3),
          '| correlation of off-diagonal attention with distance:', round(float(np.corrcoef(W[off], dist[off])[0, 1]), 3))"""))

add(md(r"""## 8. Next steps

1. `python london/model/compare_v2.py select --write` records every v2 choice (LightGBM settings and model hashes, attention lookback/LR and checkpoint hashes) in `results/protocol_v2/VALIDATION_SELECTION.json`. Commit it.
2. Only then: `lgbm.py --split test`, `compare_v2.py predict --split test` and `compare_v2.py analyze --split test`. Every table is headed **POST-TEST**.
3. **Clean check on 2025** once 2025 ERA5 arrives: the frozen v2 models, scored once against v1 and ridge on the stations with ≥ 50% valid 2025 PM2.5. No refitting and no new choices after 2025 is opened."""))

add(md(r"""### Post-test 2024 results

Produced once, after the selection file above was committed (`results/protocol_v2/analysis_test.md`). **Post-test**: both candidates were designed after v1's 2024 result was known, so read these as supporting evidence, not a confirmatory test."""))
add(code("""p = R2/'analysis_test.md'
display(Markdown(p.read_text()) if p.exists() else 'not scored yet')"""))

nb = nbf.v4.new_notebook(cells=cells, metadata={'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'}})
out = Path(__file__).resolve().parent/'02_london_stronger_candidates.ipynb'
nbf.write(nb, out)
print('wrote', out)
