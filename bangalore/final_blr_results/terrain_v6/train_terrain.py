#!/usr/bin/env python3
"""Terrain variants of the Bengaluru final model (V5 ST-PIGNN + daily lag), train/validation only.

Same design as London (london/model/terrain_models.py): three variants of identical size
  lag24_tscaled           edges = distance km + hourly wind along the arc; no terrain
  lag24_terrain           + SRTM ground elevation / TPI node channels, per-arc height difference,
                          ridge barrier and wind x grade (uphill vs downhill transport)
  lag24_terrain_shuffled  the same with terrain reassigned to the wrong stations (seed 4201)
x 5 horizons x 5 seeds, V5 learning rates and the V5 training loop (train_graph_lag.train_cell),
written to final_blr_results/terrain_v6/training/. The V5 lag24 runs are the no-change reference.

Run from bangalore/:
  PYTHONPATH=.:../london/model python final_blr_results/terrain_v6/train_terrain.py --stage smoke|train
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]/'london/model'))
from terrain_models import edge_sequence_torch, load_terrain, make_terrain_stpignn, node_channels, static_edge  # noqa: E402

import final_blr_results.controlled_validation_v5.scripts.train_graph_lag as v5  # noqa: E402
from final_blr_results.controlled_validation_v3.scripts.train_controls import HORIZONS, SEEDS, atomic_json  # noqa: E402
from scripts.benchmark_v2j import seed_all  # noqa: E402

ELEV_CHANNEL = 12
VARIANTS = ('lag24_tscaled', 'lag24_terrain', 'lag24_terrain_shuffled')
v5.V5 = HERE  # train_cell writes to <V5>/training/<variant>/h<h>_seed<seed>: redirect into terrain_v6


class TerrainContext(v5.ExperimentalContext):
    def __init__(self, horizon, variant):
        super().__init__(horizon, 'lag24')
        self.variant = variant
        tv = variant.replace('lag24_', '')
        self.terrain = load_terrain('bangalore', np.asarray(self.station_ids).astype(str), tv)
        nodes = node_channels(self.terrain, tv)
        self.features[:, :, ELEV_CHANNEL] = nodes[None, :, 0]  # (was SRTM z-score; tscaled zeroes it)
        # extra node channels go *before* the 3 daily-lag channels, which batches() writes at 18..20
        f = self.features
        self.features = np.ascontiguousarray(np.concatenate(
            (f[..., :18], np.broadcast_to(nodes[None, :, 1:], (*f.shape[:2], 2)), f[..., 18:]), -1), dtype=np.float32)
        s, d = self.edge_index.cpu().numpy()
        self.static_edge = static_edge(self.terrain, s, d, tv)
        self._edge_seq = None

    def batches(self, name, shuffle_seed=None):
        if not hasattr(self, '_wind_t'):  # on the device once; per batch only an index
            self._wind_t = torch.as_tensor(self.wind_along, device=self.device)
            self._static_t = torch.as_tensor(self.static_edge, device=self.device)
        for b in super().batches(name, shuffle_seed):
            cutoff = b[0] - self.horizon
            window = torch.as_tensor(np.maximum(0, cutoff[:, None] - np.arange(self.history - 1, -1, -1)[None, :]), device=self.device)
            self._edge_seq = edge_sequence_torch(self._static_t, self._wind_t[window])
            yield b

    def make(self, name):
        return make_terrain_stpignn(self.features.shape[-1], int(self.cfg['neural_hidden_dim'])).to(self.device)

    def forward(self, model, name, x, anchor, wind):
        anchor_z = (torch.log1p(anchor.clamp_min(0)) - self.mu)/self.sd
        return model(x, self.edge_index, self._edge_seq) + anchor_z


def patch_lag_channels():
    """V5's batches() writes the daily lag at fixed channels 18..20; the two TPI channels sit at 18, 19,
    so shift the writes by two by wrapping the parent generator on a 23-channel array."""
    orig = v5.ExperimentalContext.batches

    def batches(self, name, shuffle_seed=None):
        if not isinstance(self, TerrainContext):
            yield from orig(self, name, shuffle_seed); return
        full = self.features
        base = np.ascontiguousarray(np.concatenate((full[..., :18], full[..., 20:]), -1))
        self.features = base
        try:
            for index, x, y, valid, anchor, wind in orig(self, name, shuffle_seed):
                cutoff = index - self.horizon
                window = np.maximum(0, cutoff[:, None] - np.arange(self.history - 1, -1, -1)[None, :])
                tpi = torch.as_tensor(full[window][..., 18:20], device=self.device)
                yield index, torch.cat((x[..., :18], tpi, x[..., 18:]), -1), y, valid, anchor, wind
        finally:
            self.features = full
    v5.ExperimentalContext.batches = batches


patch_lag_channels()


def main():
    p = argparse.ArgumentParser(); p.add_argument('--stage', choices=['smoke', 'train'], required=True)
    a = p.parse_args()
    if a.stage == 'smoke':
        for v in VARIANTS:
            ctx = TerrainContext(6, v); seed_all(11)
            index, x, y, valid, anchor, wind = next(ctx.batches('train'))
            assert x.shape[-1] == 23, x.shape
            model = ctx.make('stpignn_lambda0'); z = ctx.forward(model, 'stpignn_lambda0', x, anchor, wind)
            loss = ((z - (torch.log1p(y.clamp_min(0)) - ctx.mu)/ctx.sd).square()*valid).sum()/valid.sum()
            loss.backward(); assert bool(torch.isfinite(loss))
            print(json.dumps(dict(variant=v, batch=list(x.shape), edges=int(ctx.edge_index.shape[1]),
                                  params=sum(q.numel() for q in model.parameters()), loss=float(loss.detach()))), flush=True)
        return
    rows = []
    for h in HORIZONS:
        for v in VARIANTS:
            ctx = TerrainContext(h, v)
            for seed in SEEDS:
                rows.append(v5.train_cell(ctx, seed)); print(json.dumps(rows[-1]), flush=True)
    atomic_json(HERE/'training'/'train_summary.json', rows)
    (HERE/'training'/'COMPLETE').write_text('COMPLETE\n')


if __name__ == '__main__':
    main()
