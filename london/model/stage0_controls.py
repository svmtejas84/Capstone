#!/usr/bin/env python3
"""Stage 0 wind check: control versions of ST-PIGNN v2 on London 2025 validation (docs/PROTOCOL_STAGE0.md).

Every version is ST-PIGNN v2 with the same inputs, training loop, scored station-hours and initial weights per
seed. Only the transport information (or the one part named) changes:

  shuffled_wind   the wind field used for transport is permuted across hours within each month (whole field moved
                  together); the ordinary weather inputs keep the real wind
  swapped_map     station positions are permuted between stations (graph, distances and bearings follow)
  distance_only   distances kept, every wind-derived transport feature set to 0
  no_transport    no distances, wind or geography: local messages from all stations, transport features 0
  self_only       no other station's sequence: self loops and self-attention only
  raw_metres      distance in metres instead of tens of km (the v1 scaling defect)
  no_embedding    no learned station embedding

  smoke     one batch per version, no optimiser step: shapes, finite gradients, and the invariants above
  train     126 restart-safe cells; several workers may run at once (one lock per cell)
  status    how many cells are finished
  predict   2025 validation predictions of the reference and every version
  analyze   the frozen tests and the pass mark

This file never reads the 2026 test period.
Usage: LONDON_PROTOCOL=v4 PYTHONPATH=london/.deps:bangalore python london/model/stage0_controls.py train
"""
from __future__ import annotations

import argparse
import fcntl
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import holm, paired  # noqa: E402
from context import CFG, DATA, PROTOCOL, RUNS, SEEDS, directed_knn_graph  # noqa: E402
from stpignn_v2 import STPIGNN2, V2Context  # noqa: E402
from train import atomic_json, seed_all, sha, train_cell  # noqa: E402

assert PROTOCOL == 'v4', 'Stage 0 is defined on London protocol v4 (LONDON_PROTOCOL=v4)'
VERSIONS = ['shuffled_wind', 'swapped_map', 'distance_only', 'no_transport', 'self_only', 'raw_metres', 'no_embedding']
HORIZONS0 = [1, 3, 6]
LRS = [0.0003, 0.001]
WINDLESS = {'distance_only', 'no_transport', 'self_only'}  # the wind-ordering penalty needs wind, so lambda is 0 here
TRAIN = DATA/'training_stage0'
PRED = DATA/'validation_predictions'
OUT = RUNS.parent/'stage0'
LR_FILE = OUT/'lr_selection.json'
PRIMARY = ['shuffled_wind', 'swapped_map']
MIN_GAIN = 0.005   # of the control's MAE
MIN_SEEDS = 4
EXPECTED = len(VERSIONS)*len(HORIZONS0)*(len(LRS) + len(SEEDS) - 1)


def reference():
    """The frozen v2 settings per horizon (chosen on 2025 validation in protocol v4)."""
    return {int(k): v for k, v in json.loads((RUNS/'v2_grid_selection.json').read_text())['selected'].items()}


class ControlModel(STPIGNN2):
    """STPIGNN2 with an unchanged construction order, so equal seeds start from equal weights."""

    def __init__(self, *args, version, **kwargs):
        super().__init__(*args, **kwargs)
        self.version = version
        if version == 'no_embedding':
            self.station.weight.requires_grad_(False)
            self.station.weight.zero_()

    def attention_bias(self, pair):
        bias = super().attention_bias(pair)
        if self.version == 'self_only':
            n = bias.shape[-1]
            bias = bias.masked_fill(~torch.eye(n, dtype=torch.bool, device=bias.device), float('-inf'))
        return bias


class ControlContext(V2Context):
    def __init__(self, horizon, lookback, version, seed, device=None):
        assert version in VERSIONS
        super().__init__(horizon, lookback, device=device)
        self.version, self.control_seed = version, seed
        z = np.load(self._arr())
        u, v = z['wind_u'].copy(), z['wind_v'].copy()
        xy, edge = self.xy, self.edge_np
        rng = np.random.default_rng(7000 + seed)  # one fixed shuffle per training seed
        if version == 'shuffled_wind':
            month = self.times.year.to_numpy()*12 + self.times.month.to_numpy()
            order = np.arange(len(month))
            for key in np.unique(month):
                idx = np.flatnonzero(month == key)
                order[idx] = rng.permutation(idx)
            u, v = u[order], v[order]
        elif version == 'swapped_map':
            xy = xy[rng.permutation(self.n)]
            edge = directed_knn_graph(xy, CFG['station_graph_neighbours'])[0].numpy()
        elif version == 'no_transport':
            i, j = np.nonzero(~np.eye(self.n, dtype=bool))
            edge = np.stack((j, i))
        elif version == 'self_only':
            edge = np.stack((np.arange(self.n), np.arange(self.n)))
        self._transport(xy, edge, u, v)
        self.variant = f'stage0_{version}_L{lookback}'

    def _transport(self, xy, edge, u, v):
        """Rebuild everything V2Context and the penalty derive from positions, graph and wind."""
        self.xy = xy
        self._set_edges(edge)
        self._wind(u, v)
        self.speed = np.hypot(u, v).astype(np.float32)
        self.towards = np.where(self.speed > 0, np.arctan2(u, v), np.nan)
        i, j = np.meshgrid(np.arange(self.n), np.arange(self.n), indexing='ij')
        delta = xy[i] - xy[j]
        self.pair_km = np.linalg.norm(delta, axis=-1)/1000.0
        self.pair_bearing = np.arctan2(delta[..., 0], delta[..., 1])
        self.edge_km, self.edge_bearing = self.edge_length/1000.0, self.bearing

    def batches(self, name, shuffle_seed=None):
        if name == 'test':
            raise PermissionError('Stage 0 never reads the 2026 test period')
        for b in super().batches(name, shuffle_seed):
            if self.version == 'distance_only':
                self._edge[..., 1:] = 0; self._pair[..., 2:5] = 0
            elif self.version in ('no_transport', 'self_only'):
                self._edge.zero_(); self._pair[..., :5] = 0
            elif self.version == 'raw_metres':
                self._edge[..., 0] *= 1e4; self._pair[..., 0] *= 1e4  # tens of km -> m
            yield b

    def make(self):
        return ControlModel(self.features.shape[-1], self.n, self.edge_np[0], self.edge_np[1],
                            int(self.cfg['neural_hidden_dim']), version=self.version).to(self.device)


def cell_dir(version, h, lr, seed):
    return TRAIN/version/f'h{h}_lr{lr:g}_seed{seed}'


def lr_cells():
    return [(v, h, lr, 11) for h in HORIZONS0 for v in VERSIONS for lr in LRS]


def seed_cells(selected):
    return [(v, h, selected[v][str(h)], s) for h in HORIZONS0 for s in SEEDS[1:] for v in VERSIONS]


def finished(cell):
    return (cell_dir(*cell)/'COMPLETE.json').exists()


def select_lrs():
    if LR_FILE.exists():
        return json.loads(LR_FILE.read_text())['selected']
    selected = {}
    for v in VERSIONS:
        selected[v] = {}
        for h in HORIZONS0:
            rows = [json.loads((cell_dir(v, h, lr, 11)/'COMPLETE.json').read_text()) for lr in LRS]
            selected[v][str(h)] = min(rows, key=lambda r: (round(r['validation_mae'], 4), r['learning_rate']))['learning_rate']
    atomic_json(LR_FILE, dict(rule='seed 11; lowest validation MAE (4 dp); ties to the lower LR', selected=selected))
    return selected


def fit(cell):
    """Train one cell if nobody else holds it. Returns True if this worker ran it."""
    version, h, lr, seed = cell
    out = cell_dir(*cell); out.mkdir(parents=True, exist_ok=True)
    with (out/'cell.lock').open('w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        if finished(cell):
            return True
        ref = reference()[h]
        lam = 0.0 if version in WINDLESS else ref['lam']
        ctx = ControlContext(h, ref['lookback'], version, seed)
        rec = train_cell(ctx, out, lr, seed, 'actual_wind' if lam else None, lam)
        print(json.dumps(rec | dict(version=version)), flush=True)
        del ctx; torch.cuda.empty_cache()
    return True


def work_through(cells):
    while True:
        todo = [c for c in cells if not finished(c)]
        if not todo:
            return
        if not any([fit(c) for c in todo]):
            time.sleep(60)  # the rest are held by another worker


def train():
    OUT.mkdir(parents=True, exist_ok=True); TRAIN.mkdir(parents=True, exist_ok=True)
    work_through(lr_cells())
    work_through(seed_cells(select_lrs()))


def status():
    n = len(list(TRAIN.glob('*/*/COMPLETE.json')))
    print(f'{n}/{EXPECTED}')
    return n


def smoke():
    ref = reference()
    base = V2Context(1, ref[1]['lookback'])
    b0 = next(base.batches('train')); e0, p0 = base._edge.clone(), base._pair.clone()
    seed_all(11); w0 = base.make().state_dict()
    for version in VERSIONS:
        ctx = ControlContext(1, ref[1]['lookback'], version, 11)
        b = next(ctx.batches('train')); e, p = ctx._edge, ctx._pair
        assert all(torch.equal(x, y) for x, y in zip(b[1:5], b0[1:5])), 'inputs, targets, mask or anchor differ'
        assert all(np.array_equal(ctx.hours[k], base.hours[k]) for k in ('train', 'validation'))
        if version == 'shuffled_wind':
            assert torch.equal(p[..., :2], p0[..., :2]) and torch.equal(e[..., 0], e0[..., 0])
            assert not torch.allclose(p[..., 2], p0[..., 2])
            speeds = lambda c: np.sort(c.speed[(c.times.year == 2024) & (c.times.month == 5)], 0)
            assert np.array_equal(speeds(ctx), speeds(base)) and not np.array_equal(ctx.speed, base.speed)
        elif version == 'swapped_map':
            assert np.allclose(np.sort(ctx.pair_km.ravel()), np.sort(base.pair_km.ravel()))
            assert not np.allclose(ctx.pair_km, base.pair_km) and ctx.edge_np.shape == base.edge_np.shape
            assert np.array_equal(ctx.speed, base.speed)
        elif version == 'distance_only':
            assert torch.equal(p[..., :2], p0[..., :2]) and not p[..., 2:5].any() and not e[..., 1:].any()
        elif version in ('no_transport', 'self_only'):
            assert not p[..., :5].any() and not e.any()
        elif version == 'raw_metres':
            assert torch.allclose(e[..., 0], e0[..., 0]*1e4) and torch.equal(p[..., 1:], p0[..., 1:])
        else:
            assert torch.equal(e, e0) and torch.equal(p, p0)
        seed_all(11); model = ctx.make(); w = model.state_dict()
        for k in w0:
            assert (version == 'no_embedding' and k == 'station.weight') or torch.equal(w[k], w0[k]), k
        _, x, y, valid, anchor, _ = b
        z = ctx.forward(model, x, anchor)
        assert torch.allclose(z, (torch.log1p(anchor.clamp_min(0)) - ctx.mu)/ctx.sd)
        torch.nn.init.normal_(model.head[-1].weight, std=0.02)  # the zero head would hide gradients further down
        z = ctx.forward(model, x, anchor)
        target = (torch.log1p(y.clamp_min(0)) - ctx.mu)/ctx.sd
        loss = ((z - target).square()*valid).sum()/valid.sum(); loss.backward()
        assert bool(torch.isfinite(loss)) and all(q.grad is None or bool(torch.isfinite(q.grad).all()) for q in model.parameters())
        # does station 0's forecast react to station 1's own sequence?
        model.eval()
        with torch.no_grad():
            x2 = x.clone(); x2[:, :, 1] += 1.0
            moved = float((model(x2, ctx._edge, ctx._pair) - model(x, ctx._edge, ctx._pair))[:, 0].abs().max())
        assert (moved == 0) if version == 'self_only' else (moved > 0), (version, moved)
        print(json.dumps(dict(version=version, edges=int(ctx.edge_np.shape[1]), loss=float(loss), other_station_effect=moved)), flush=True)
        del ctx, model
    print('smoke passed; no optimiser step was taken')


def reference_dir(h, seed):
    from train_v4 import TRAIN as T, cell_name
    r = reference()[h]
    return T/('grid' if seed == 11 else 'seeds')/cell_name(h, r['lookback'], r['learning_rate'], r['lam'], seed)


def predict():
    selected = select_lrs()
    for h in HORIZONS0:
        for version in ['real'] + VERSIONS:
            for seed in SEEDS:
                out = PRED/f'stage0_{version}'/f'h{h}_seed{seed}.npz'
                if out.exists():
                    continue
                d = reference_dir(h, seed) if version == 'real' else cell_dir(version, h, selected[version][str(h)], seed)
                rec = json.loads((d/'COMPLETE.json').read_text())
                assert sha(d/'best.pt') == rec['checkpoint_sha256'], d
                lb = reference()[h]['lookback']
                ctx = V2Context(h, lb) if version == 'real' else ControlContext(h, lb, version, seed)
                assert rec['array_sha256'] == ctx.array_sha256
                m = ctx.make()
                m.load_state_dict(torch.load(d/'best.pt', map_location=ctx.device, weights_only=False)['state_dict'])
                r = ctx.evaluate(m, 'validation', collect=True)
                assert abs(r['mae'] - rec['validation_mae']) < 1e-3, (d, r['mae'], rec['validation_mae'])
                out.parent.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(out, **{k: r[k] for k in ('pred', 'truth', 'time_index', 'station_index')})
                del ctx, m; torch.cuda.empty_cache()


def load(version, h):
    zs = [np.load(PRED/f'stage0_{version}'/f'h{h}_seed{s}.npz') for s in SEEDS]
    for z in zs[1:]:
        assert all(np.array_equal(z[k], zs[0][k]) for k in ('time_index', 'station_index', 'truth'))
    preds = [z['pred'] for z in zs]
    return dict(t=zs[0]['time_index'], s=zs[0]['station_index'], y=zs[0]['truth'], seeds=preds, pred=np.mean(preds, 0))


def analyze():
    data = {h: {v: load(v, h) for v in ['real'] + VERSIONS} for h in HORIZONS0}
    err = lambda p, e: float(np.abs(p - e['y']).mean())
    out = {}
    for v in VERSIONS:
        rows = []
        for h in HORIZONS0:
            A, B = data[h]['real'], data[h][v]
            assert np.array_equal(A['t'], B['t']) and np.array_equal(A['s'], B['s']) and np.array_equal(A['y'], B['y'])
            r = paired(A['t'], A['y'], A['pred'], B['pred'])
            r.update(horizon=h, matched_seeds_better=sum(err(a, A) < err(b, B) for a, b in zip(A['seeds'], B['seeds'])),
                     gain=-r['diff_mae']/r['mae_b'])
            rows.append(r)
        for r in holm(rows):
            r['passes'] = bool(r['ci_high'] < 0 and r['p_holm'] < .05 and r['matched_seeds_better'] >= MIN_SEEDS and r['gain'] >= MIN_GAIN)
        out[v] = rows
    verdict = all(out[v][0]['passes'] for v in PRIMARY)
    md = ['# Stage 0: does the wind help ST-PIGNN v2? London 2025 validation', '',
          'Difference = real v2 minus the control; negative means the real wind and map are better. Five-seed ensembles, '
          '7-day block bootstrap CI, sign-flip p with Holm over the three horizons.', '',
          f"**Pass mark (1 h, against shuffled wind and swapped map): {'PASSED' if verdict else 'FAILED'}**", '',
          '| Version | ' + ' | '.join(f'{h} h' for h in HORIZONS0) + ' |', '|---|' + '---|'*len(HORIZONS0)]
    for v in ['real'] + VERSIONS:
        md.append(f'| {v} | ' + ' | '.join(f"{err(data[h][v]['pred'], data[h][v]):.4f}" for h in HORIZONS0) + ' |')
    md += ['', '| Control | Horizon | Difference | 95% CI | Holm p | Matched seeds better | Gain | Passes |', '|---|---|---|---|---|---|---|---|']
    for v, rows in out.items():
        md += [f"| {v} | {r['horizon']} h | {r['diff_mae']:+.4f} | [{r['ci_low']:+.4f}, {r['ci_high']:+.4f}] | {r['p_holm']:.4f} | "
               f"{r['matched_seeds_better']}/5 | {100*r['gain']:+.2f}% | {'yes' if r['passes'] else 'no'} |" for r in rows]
    OUT.mkdir(parents=True, exist_ok=True)
    atomic_json(OUT/'stage0.json', dict(passed=verdict, contrasts=out))
    (OUT/'stage0.md').write_text('\n'.join(md) + '\n')
    print('\n'.join(md))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['smoke', 'train', 'status', 'predict', 'analyze'])
    {'smoke': smoke, 'train': train, 'status': status, 'predict': predict, 'analyze': analyze}[ap.parse_args().cmd]()
