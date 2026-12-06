#!/usr/bin/env python3
"""Builds 01_london_replication_training.ipynb. Edit here, then run: python london/notebooks/build_01.py"""
from pathlib import Path

import nbformat as nbf

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = []
add = cells.append

add(md(r"""# London 01: does the Bengaluru model work with rich data?

This notebook explains, step by step, **how** the London experiment is run and **why** each step is done that way. Every code cell shows or runs the real code, so what you see here is what the training process does.

**The question.** In Bengaluru the GINEConv-GRU graph model (`STPIGNN`) was trained on a small, gappy network. London has 21 reference PM2.5 stations with about 10× more observed hours per station. If the model is genuinely useful, it should clearly beat simple forecasts here. If it cannot beat them even with rich data, the Bengaluru result was not about data scarcity.

**How to use this notebook**

* Run it top to bottom. Nothing here touches the 2024 test year (it is locked in code, see section 8).
* Training runs as a **background process**. Closing the notebook or the browser does not stop it. Section 9 starts it (safe to run twice) and shows it live.
* Full protocol: [`docs/LONDON_PROTOCOL_V1.md`](../docs/LONDON_PROTOCOL_V1.md). Running record of what happened and when: [`logs/EXPERIMENT_LOG.md`](../logs/EXPERIMENT_LOG.md).

| Section | What it covers |
|---|---|
| 1 | The verdict rule, fixed before any results |
| 2 | The data and the chronological split |
| 3 | Causality: what the model may and may not see |
| 4 | The station graph and the wind masks |
| 5 | The model, layer by layer (where the code lives) |
| 6 | The training loop and how the checkpoint is chosen |
| 7 | The training stages and why each exists |
| 8 | Simple baselines and the test lock |
| 9 | Start and watch training live |
| 10 | Validation results so far |
| 11 | What happens after training |"""))

add(md("""### Setup

Puts the London model code (`london/model`), the Bengaluru package (`bangalore`, which holds the model class) and the local dependencies on the path. `monitor` is a read-only viewer, `context` builds the data and graph, `train` is the training driver."""))
add(code("""import sys, json, inspect
from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt
LONDON = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd() / 'london'
sys.path[:0] = [str(LONDON/'model'), str(LONDON.parent/'bangalore'), str(LONDON/'.deps')]
import monitor, context, train, baselines
RESULTS = LONDON/'results/protocol_v1'
print('London folder:', LONDON)"""))

add(md(r"""## 1. The verdict rule (fixed before any model result was looked at)

A comparison is only honest if the rule is written down before the numbers exist. This rule is in the protocol document and was committed when only baseline validation scores were visible.

* **Model:** the Bengaluru `STPIGNN` on the original 4-nearest-neighbour graph, no wind penalty, at the learning rate chosen on validation. Prediction = **mean of 5 seeds** (11, 23, 37, 51, 79, the Bengaluru seeds). Averaging seeds removes luck from a single initialisation.
* **Comparator:** the **best simple baseline at each horizon, chosen on 2023 validation**. Choosing it on validation (not on the test year) means we cannot pick whichever baseline happens to make the model look good.
* **Test:** 2024, scored **once**. The statistic is the paired MAE difference (model − baseline) on exactly the same hours and stations.
* **Uncertainty:** 2,000 **seven-day moving-block bootstrap** resamples. Hourly errors are strongly autocorrelated, so resampling single hours would give falsely narrow intervals; seven-day blocks keep weekly pollution episodes intact.
* **Multiple horizons:** Holm correction across the 5 horizons, so testing five times does not inflate false wins.
* **Outcome per horizon:** *works* = 95% CI entirely below 0 **and** all 5 seeds individually better. *Does not beat baselines* = CI entirely above 0. Anything else = *inconclusive*."""))

add(md(r"""## 2. The data and the chronological split

**How.** `london/model/build_arrays.py` turns the cleaned LAQN + ERA5 dataset into one array `features[hour, station, channel]` covering 2021–2024 hourly, plus the PM2.5 target and masks. Every normalisation statistic (means, SDs) is computed on **2021–22 only**, so nothing about 2023 or 2024 leaks into the inputs.

**Channels (16 base + 5 added in `context.py` = 21):**
* PM2.5, PM10, NO2: each as *value* (log, standardised), *valid* flag (1 if measured) and *age* (hours since last real measurement, capped at 168 h). Missing values are set to 0 with the flag, never interpolated, because interpolation would use the future.
* ERA5 weather at each station: wind u/v, temperature, humidity, pressure, precipitation (retrospective reanalysis, i.e. "perfect weather").
* Elevation (constant per station).
* Added at training time: a "target not observed" flag and hour-of-day / day-of-week as sine/cosine.

**Why this split.** Train 2021–22 (two full seasonal cycles), validate 2023, test 2024. Time order means the model is always tested on a future it never saw. A **24-hour embargo** drops the first day of validation and test as targets, so a forecast near the boundary cannot be graded on hours that overlap training inputs."""))
add(code("""summary = json.loads((RESULTS/'arrays_summary.json').read_text())
fit = json.loads((LONDON/'data/processed/model/protocol_v1/london_v1_fit.json').read_text())
print('array shape [hours, stations, channels]:', summary['shape'])
print('array SHA-256 (every result records this):', summary['sha256'][:16], '...')
print('periods:', {k: f"{a[:10]} to {b[:10]}" for k, (a, b) in fit['periods'].items()}, '| embargo:', fit['embargo_hours'], 'h')
print('observed PM2.5 targets per period:', summary['observed_targets_by_period'])
pd.DataFrame({'channel': summary['channels']})"""))
add(code("""net = pd.read_csv(RESULTS/'network.csv')
print(len(net), 'stations, chosen because each has >= 50% valid PM2.5 hours in train, validation AND test')
net.head(25)"""))

add(md(r"""## 3. Causality: what the model may and may not see

**How.** To forecast hour **T** at horizon **h**, the forecast is *issued* at **c = T − h**. The model gets the 12 hours ending at c (`window` below) and nothing later. Pollutant channels are additionally **lagged one row**: the value stored at hour c is the measurement from c − 1, because an hourly average for hour c is only published after hour c ends.

**Why.** If any input came from after the issue time, the model would be "forecasting" with information it could not have in real use, and it would beat baselines for the wrong reason. The `assert` lines in `batches()` check this on every batch, for every fit.

The model also predicts a **correction to the last observed PM2.5** (the *anchor*), not the raw value. That makes "no change" (persistence) the starting point, so any gain must come from learning something beyond it."""))
add(code("""print(inspect.getsource(context.LondonContext.batches))"""))
add(code("""ctx = context.LondonContext(6, 'original', device='cpu')
index, x, y, valid, anchor, _ = next(ctx.batches('validation'))
T = ctx.times[index[0]]; c = ctx.times[index[0] - ctx.horizon]
print(f'one batch: x = {tuple(x.shape)}  [forecasts, lookback hours, stations, channels]')
print(f'first target hour T = {T}, horizon 6 h, issue time c = {c}')
print(f'inputs cover {ctx.times[index[0]-ctx.horizon-ctx.history+1]} .. {c}  (12 hours, none after c)')
print('scored hours per split at 6 h:', {k: len(v) for k, v in ctx.hours.items()})"""))

add(md(r"""## 4. The station graph and the wind masks

**How.** Stations are placed in UTM 30N (metres). Each station receives arcs from its **4 nearest neighbours** (directed, as in Bengaluru). Each arc carries its length as the edge feature (log of distance).

Two control graphs answer **RQ1** (does the graph matter?):
* **self_loops**: each station only sees itself. If this does as well, neighbours add nothing.
* **rewired**: arcs are shuffled while keeping every station's in- and out-degree (seed 2026). Same amount of connection, wrong geography. If this does as well, the specific London geography adds nothing.

**Wind masks (RQ3).** An arc is "downwind-active" at an hour when the ERA5 wind at the arc's source station blows within ±37.5° of the arc direction. London has per-station wind; Bengaluru had one series for the city. The wind penalty pushes predictions along active arcs to be smooth. Fake masks (shuffled in time, reversed, always-north) test whether *real* wind is what helps."""))
add(code("""fig, ax = plt.subplots(figsize=(7, 6))
xy = ctx.xy / 1000
for s, d in ctx.edge_np.T:
    ax.annotate('', xy=xy[d], xytext=xy[s], arrowprops=dict(arrowstyle='->', alpha=.4))
ax.scatter(*xy.T, zorder=3)
for i, code_ in enumerate(ctx.station_ids): ax.text(*xy[i], ' ' + code_, fontsize=8)
ax.set_title('21 stations, directed 4-nearest-neighbour graph (UTM km)'); ax.set_aspect('equal'); plt.show()
print('arcs:', ctx.edge_np.shape[1], '| median arc length:', round(float(np.median(ctx.edge_length))/1000, 2), 'km')
print('stations with no incoming arc (reported, not fixed, to match Bengaluru):',
      [str(ctx.station_ids[i]) for i in np.where(np.bincount(ctx.edge_np[1], minlength=ctx.n) == 0)[0]])
print('share of arc-hours that are downwind-active in training:', round(float(ctx.corrected_wind_mask[ctx.train_period].mean()), 3))"""))

add(md(r"""## 5. The model, layer by layer

**Where the code lives** (useful for a demo):
* Model class: `bangalore/gnn/model.py`, class `STPIGNN` (from line 22). Built by `make_model('stpignn_corrected', ...)` in `bangalore/src/stpignn/models_v2.py`.
* Graph builder: `bangalore/src/stpignn/station_graph.py` (`directed_knn_graph`).
* Wind penalty: `bangalore/src/stpignn/physics_v2.py` (`batched_penalty`).
* London wrapper (data, graph, masks, test lock): `london/model/context.py`. Training driver: `london/model/train.py`.

**What happens to one forecast**, for each of the 12 lookback hours separately:
1. `node_encoder` (Linear 21 → 64) turns each station's channels into a 64-number embedding.
2. Two **GINEConv** layers pass messages along the graph arcs. Each station adds up its neighbours' embeddings (modulated by the arc-length feature) and runs the sum through a small MLP. LayerNorm, ReLU, dropout and a **residual** connection keep training stable.

Then, per station:
3. A **GRU** reads the 12 spatial embeddings in time order and keeps a running memory of the trend.
4. `head` (Linear 64 → 1) gives one number: the correction to the anchor in standardised log units.
5. `forward` in `context.py` adds the anchor back and the evaluator converts to µg/m³ with `expm1`.

**Why this design.** It is unchanged from Bengaluru apart from the input width (21 channels instead of Bengaluru's count), so London tests the *same* model, not a re-tuned one."""))
add(code("""from gnn.model import STPIGNN
print(inspect.getsource(STPIGNN))"""))
add(code("""model = ctx.make()
rows = [(name, tuple(p.shape), p.numel()) for name, p in model.named_parameters()]
table = pd.DataFrame(rows, columns=['parameter', 'shape', 'count'])
print('total trainable parameters:', table['count'].sum())
table"""))
add(code("""print(inspect.getsource(context.LondonContext.forward))"""))

add(md(r"""## 6. The training loop and how the checkpoint is chosen

**How** (`train.train_cell`, printed below), for one *cell* = one (graph variant, horizon, seed, penalty) combination:
* **Loss:** mean squared error in standardised log PM2.5, only on hours/stations where the target was really measured (`valid`). Log space stops a few pollution spikes from dominating.
* **Optimiser:** AdamW, weight decay 0.01, gradient clipping at 0.3, batch 512 forecasts, up to 30 epochs. Training hours are reshuffled each epoch with a seed derived from the cell seed, so every run is reproducible.
* **Penalty (RQ3 cells only):** `loss = data + λ·penalty`, with λ ramped up over the first 5 epochs.
* **Checkpoint choice:** after each epoch the model is scored on **2023 validation** (MAE in µg/m³). The best epoch is kept, but **only from epoch 10 on** (Bengaluru rule: let the penalty warm-up settle first). Training stops after 5 epochs without improvement.
* **Restart-safe:** every epoch writes `partial.pt` (weights, optimiser, random states). If the process dies it continues mid-cell. A finished cell writes `best.pt` and `COMPLETE.json` with SHA-256 hashes of the checkpoint and the input arrays, and is never retrained.

**Why.** Selection uses only validation, so 2024 stays untouched. Hashes make every number traceable to an exact checkpoint and dataset."""))
add(code("""print(inspect.getsource(train.train_cell))"""))

add(md(r"""## 7. The training stages and why each exists

`python london/model/train.py --stage all` runs these in order (about 220 fits):

| Stage | What is trained | Fits | Question it answers |
|---|---|---|---|
| `lr` | original graph, seed 11, LR ∈ {1e-4, 3e-4, 1e-3, 3e-3} per horizon | 20 | Which learning rate to use per horizon (lowest validation MAE; ties go to the lower LR). Same procedure as Bengaluru V3. |
| `graph` | original / self_loops / rewired × 5 horizons × 5 seeds | 75 | **RQ1** and the **main verdict** (the `original` cells are the model in the verdict rule). |
| `lag` | lag24 (adds same-hour-yesterday PM2.5) × 5 horizons × 5 seeds | 25 | **RQ2**: does an explicit daily-lag input help? |
| `cross` | lag24 with self_loops / rewired at 6 h × 5 seeds | 10 | RQ2 secondary: does the graph still matter once the daily lag is in? |
| `fairness` | 6 penalty families × λ ∈ {0.06, 0.3, 1.0} at 6 h × 5 seeds | 90 | **RQ3**: does a *real* wind penalty beat fake-wind, Laplacian and no penalty, each given its best λ on validation? |

The learning rates chosen by the `lr` stage:"""))
add(code("""lr = json.loads((RESULTS/'lr_selection.json').read_text()) if (RESULTS/'lr_selection.json').exists() else None
if lr is None: print('lr stage not finished yet')
else:
    print(lr['rule']); print('selected:', lr['selected'])
    display(pd.DataFrame(lr['cells']).pivot(index='learning_rate', columns='horizon_hours', values='validation_mae').round(3))"""))

add(md(r"""## 8. Simple baselines and the test lock

**Baselines** (`london/model/baselines.py`), scored on **exactly the same** hours and stations as the neural model:
* **persistence**: the last observed PM2.5 before the issue time.
* **same_hour_yesterday**: the value 24 h before the target, if it was known at issue time (else the latest earlier value).
* **climatology**: training-period median for that station, hour of day and day of week.
* **station_train_mean**: the station's 2021–22 mean.
* **ridge**: linear regression on the same issue-hour inputs the network sees, fitted on 2021–22.

**Why these.** A forecasting model is only useful if it beats what anyone could do without it. Ridge is the strongest of these: it sees the same inputs as the network, so it separates "the inputs are informative" from "the graph network adds something".

**The test lock.** `LondonContext.batches('test')` and `baselines.py --split test` both refuse to run until `results/protocol_v1/VALIDATION_SELECTION.json` exists. That file records every choice (learning rates, λ per penalty family, best baseline per horizon) and is committed and pushed **before** 2024 is scored, so the choices cannot be adjusted after seeing the test year."""))
add(code("""b = pd.DataFrame(json.loads((RESULTS/'baselines_validation.json').read_text()))
table = b.pivot(index='method', columns='horizon_hours', values='mae').round(3)
print('2023 validation MAE (µg/m³), lower is better. Best baseline per horizon:', table.idxmin().to_dict())
table"""))
add(code("""try:
    next(ctx.batches('test'))
except PermissionError as e:
    print('test lock is working:', e)"""))

add(md(r"""## 9. Start and watch training live

`monitor.launch()` starts the training process in the background (it survives closing the notebook). Running it twice is safe: a file lock stops a second copy, and finished cells are skipped.

`monitor.watch()` refreshes every 10 seconds: one progress bar per stage, the validation curve of the cell being trained now (the dotted line marks epoch 10, where checkpoint selection starts), the last finished cells, and GPU load. Press **stop (■)** to stop watching; training keeps going. The full log is `london/logs/runs/protocol_v1_training.log`."""))
add(code("""monitor.launch()"""))
add(code("""monitor.watch(refresh=10)"""))

add(md(r"""## 10. Validation results so far (no test data)

Mean validation MAE over seeds for every finished group. The second table puts the **original-graph model** next to the **best baseline** at each horizon, both on 2023 validation. This is an early look only: the verdict is decided on 2024 with confidence intervals (section 1)."""))
add(code("""monitor.summary()"""))
add(code("""done = monitor.completed()
if done.empty or not (done.stage == 'graph').any(): print('no graph-stage cells finished yet')
else:
    neural = done[(done.stage == 'graph') & (done.variant == 'original')].groupby('horizon_hours').validation_mae.agg(['mean', 'count'])
    best = b.loc[b.groupby('horizon_hours').mae.idxmin()].set_index('horizon_hours')
    cmp = pd.DataFrame({'model_val_mae (seed mean)': neural['mean'], 'seeds done': neural['count'],
                        'best_baseline': best.method, 'baseline_val_mae': best.mae})
    cmp['difference'] = cmp.iloc[:, 0] - cmp.baseline_val_mae
    display(cmp.round(3))"""))

add(md(r"""## 11. What happens after training

1. **Write `VALIDATION_SELECTION.json`** from validation only: learning rates, the best λ per penalty family, the best baseline per horizon, and any extra candidate models (for example LightGBM or an attention graph) that are to be scored. Commit and push it.
2. **Unlock and score 2024 once** for every committed model and baseline.
3. **Analysis:** 5-seed ensembles, paired block-bootstrap CIs, Holm correction, verdict per horizon (section 1), then RQ1–RQ3.
4. Record the result in `logs/EXPERIMENT_LOG.md`. Any change to the protocol after this point is labelled as post-test."""))

nb = nbf.v4.new_notebook(cells=cells, metadata={'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'}})
out = Path(__file__).resolve().parent / '01_london_replication_training.ipynb'
nbf.write(nb, out)
print('wrote', out)
