#!/usr/bin/env python3
"""Departure-from-normal ST-PIGNN (post-hoc development after the protocol-v4 2026 scoring; both cities).

Why. In Bengaluru the learned station embedding memorised each station's level, which shifts between periods. This
model never sees an absolute level as its target. It forecasts the departure of standardised log PM2.5 from each
station's recent normal, and lets the graph carry only unusual pollution from upwind stations, delayed by advection:

    z_T = mu + sigma * ( rho * d_anchor + f_own(h_i) + gate_i * sum_j w_ji d_j(c - tau_ji) / n_i )

  mu      recent normal: mean of the station's observed z at the target hour of day over the previous 7 days,
          using only hours <= c - 1 (for h = 24 the days 2..8); fallbacks: 7-day all-hour mean, then 0
  sigma   recent spread: std of the station's observed z over hours c-168 .. c-1 (>= 24 readings), floor 0.15, else 1
  d_anchor (z of the last observed value - mu) / sigma; rho is learned and starts at 1, so the untrained model is
          exactly persistence
  d_j     departure of upwind station j at hour c - 1 - round(tau_ji), relative to j's own recent normal for that
          hour; tau_ji = distance / along-wind speed (hours), used only when the wind blows from j towards i at
          > 0.5 m/s and tau <= 24 h
  w_ji    MLP of (distance, along-wind, cross-wind, tau, i's wind speed), zero-initialised
  gate_i  sigmoid of a linear map of (h_i, i's wind speed, number of valid upwind stations): turns the graph off when
          neighbours do not help
  f_own   zero-initialised head on a GRU over 24 h of every input we have (v2's channels, including weather, calendar,
          elevation and causal summaries, plus the station's own departure series)

No station embedding. Regularised as the Bengaluru fix: dropout 0.2, weight decay 0.05, selection from epoch 1.

Arms: full | nograph (gate = 0) | shufwind (the advection term built from wind shuffled across days within each
month, seed 4303). Grid on 'full' at seed 11: LR {3e-4, 1e-3} x hidden {32, 64}; then 5 seeds of every arm.
Every choice uses validation only. 2026 numbers are post-hoc.

  LONDON_PROTOCOL=v4|v4_blr python london/model/departure.py --stage grid|seeds|all [--arms full,nograph,shufwind]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parent))
from context import DATA, HORIZONS, PROTOCOL, RUNS, SEEDS  # noqa: E402
from stpignn_v2 import V2Context  # noqa: E402
from train import atomic_json, train_cell  # noqa: E402

assert PROTOCOL.startswith('v4')
TRAIN = DATA/'training_departure'
LOOKBACK, DROPOUT, WEIGHT_DECAY = 24, 0.2, 0.05
GRID = [dict(dim=d, lr=lr) for d in (32, 64) for lr in (0.0003, 0.001)]
ARMS = ['full', 'nograph', 'shufwind']
GRID_FILE = RUNS/'departure_grid_selection.json'
NB_DIM = 5


def _nanmean_window(a, offsets):
    """mean over the given row offsets (a[t - o]), ignoring NaN; NaN where nothing is observed."""
    T = len(a); acc = np.zeros_like(a, dtype=np.float64); cnt = np.zeros_like(a, dtype=np.float64)
    for o in offsets:
        sh = np.full_like(a, np.nan, dtype=np.float64); sh[o:] = a[:T - o]
        ok = np.isfinite(sh); acc += np.where(ok, sh, 0); cnt += ok
    return np.where(cnt > 0, acc/np.maximum(cnt, 1), np.nan), cnt


def _rolling_stats(a, w=168):
    """mean and std of a over rows t-w .. t-1 (NaN ignored) and the count."""
    ok = np.isfinite(a); v = np.where(ok, a, 0.0)
    c1 = np.concatenate((np.zeros((1, a.shape[1])), np.cumsum(v, 0))); c2 = np.concatenate((np.zeros((1, a.shape[1])), np.cumsum(v*v, 0)))
    cn = np.concatenate((np.zeros((1, a.shape[1])), np.cumsum(ok, 0)))
    t = np.arange(len(a)); lo = np.maximum(t - w, 0)
    n = cn[t] - cn[lo]; s = c1[t] - c1[lo]; q = c2[t] - c2[lo]
    m = np.where(n > 0, s/np.maximum(n, 1), np.nan)
    var = np.where(n > 1, q/np.maximum(n, 1) - np.nan_to_num(m)**2, np.nan)
    return m, np.sqrt(np.maximum(var, 0)), n


class DepartureNet(nn.Module):
    def __init__(self, cin, dim, use_graph=True):
        super().__init__()
        self.inp = nn.Linear(cin, dim); self.gru = nn.GRU(dim, dim, batch_first=True); self.drop = nn.Dropout(DROPOUT)
        self.head = nn.Sequential(nn.LayerNorm(dim), nn.Linear(dim, dim), nn.GELU(), nn.Linear(dim, 1))
        nn.init.zeros_(self.head[-1].weight); nn.init.zeros_(self.head[-1].bias)
        self.rho = nn.Parameter(torch.ones(1))
        self.use_graph = use_graph
        self.edge = nn.Sequential(nn.Linear(NB_DIM, 16), nn.GELU(), nn.Linear(16, 1))
        nn.init.zeros_(self.edge[-1].weight); nn.init.zeros_(self.edge[-1].bias)
        self.gate = nn.Linear(dim + 2, 1)

    def forward(self, x, d_anchor, nb_dep, nb_feat, nb_ok, speed):
        b, l, n, _ = x.shape
        _, last = self.gru(self.inp(x).permute(0, 2, 1, 3).reshape(b*n, l, -1))
        h = self.drop(last[-1].view(b, n, -1))
        out = self.rho*d_anchor + self.head(h).squeeze(-1)
        if self.use_graph:
            w = self.edge(nb_feat).squeeze(-1)*nb_ok                       # [B, N(receiver), N(source)]
            cnt = nb_ok.sum(-1)
            nb = (w*nb_dep).sum(-1)/cnt.clamp_min(1)
            g = torch.sigmoid(self.gate(torch.cat((h, speed[..., None], (cnt/n)[..., None]), -1))).squeeze(-1)
            out = out + g*nb
        return out


class DepartureContext(V2Context):
    def __init__(self, horizon, arm, dim, device=None):
        assert arm in ARMS
        self.arm = arm
        super().__init__(horizon, LOOKBACK, use_attention=False, device=device)
        self.dim = dim; self.variant = f'dep_{arm}_d{dim}'
        self.cfg = dict(self.cfg, neural_hidden_dim=dim, neural_weight_decay=WEIGHT_DECAY)
        self.select_from = 1
        h = horizon; z = self.zobs
        # recent normal for the target hour T = c + h, known at c: days whose same hour is <= c - 1
        k0 = 1 if h < 24 else 2
        mu_T, _ = _nanmean_window(z, [24*k for k in range(k0, k0 + 7)])  # indexed by T
        m168, s168, n168 = self.roll                                       # indexed by c (rows c-168..c-1)
        mu_c = np.full_like(z, np.nan); mu_c[:len(z) - h] = mu_T[h:]        # move to issue row c
        mu_c = np.where(np.isfinite(mu_c), mu_c, m168); self.mu_c = np.nan_to_num(mu_c, nan=0.0).astype(np.float32)
        sig = np.where(n168 >= 24, np.maximum(s168, 0.15), 1.0); self.sig_c = np.nan_to_num(sig, nan=1.0).astype(np.float32)
        if arm == 'shufwind':
            rng = np.random.default_rng(4303); month = self.times.year.to_numpy()*12 + self.times.month.to_numpy()
            perm = np.arange(len(self.times))
            for key in np.unique(month):
                idx = np.flatnonzero(month == key); perm[idx] = idx[rng.permutation(len(idx))]
            self.adv_speed, self.adv_towards = self.speed[perm], self.towards[perm]
        else:
            self.adv_speed, self.adv_towards = self.speed, self.towards

    def _extra(self):
        """v2's summaries plus the station's own departure series: row t holds hour t-1 (causal, like the inputs)."""
        base = super()._extra()
        y = np.where(self.observed, np.log1p(np.clip(np.nan_to_num(self.y), 0, None)), np.nan)
        self.zobs = ((y - self.mu)/self.sd).astype(np.float64)               # observed z at hour t
        self.norm_hod, _ = _nanmean_window(self.zobs, [24*k for k in range(1, 8)])  # j's normal for hour t (days before)
        self.roll = _rolling_stats(self.zobs)                                # stats of hours t-168 .. t-1
        m, s, n = self.roll
        spread = np.where(n >= 24, np.maximum(s, 0.15), 1.0)
        self.dep_hour = (self.zobs - np.where(np.isfinite(self.norm_hod), self.norm_hod, m))/spread   # departure at hour t
        prev = np.full_like(self.dep_hour, np.nan); prev[1:] = self.dep_hour[:-1]                   # row t <- hour t-1
        ch = np.stack((np.nan_to_num(prev, nan=0.0), np.isfinite(prev).astype(float)), -1)
        return np.concatenate((base, ch.astype(np.float32)), -1)

    def batches(self, name, shuffle_seed=None):
        n = self.n; T = len(self.times)
        for b in super().batches(name, shuffle_seed):
            index, anchor = b[0], b[4]
            c = index - self.horizon
            mu, sig = self.mu_c[c], self.sig_c[c]
            az = (np.log1p(np.clip(anchor.cpu().numpy(), 0, None)) - self.mu)/self.sd
            d_anchor = (az - mu)/sig
            spd, to = self.adv_speed[c], self.adv_towards[c]                  # wind at the source stations, at c
            ang = to[:, None, :] - self.pair_bearing[None]                    # source j's wind on j -> i
            along = np.nan_to_num(spd[:, None, :]*np.cos(ang), nan=0.0); cross = np.nan_to_num(spd[:, None, :]*np.sin(ang), nan=0.0)
            tau = np.where(along > 0.5, self.pair_km[None]/np.maximum(along*3.6, 1e-3), np.inf)
            ok = (tau <= 24) & ~np.eye(n, dtype=bool)[None]
            lag = np.clip(c[:, None, None] - 1 - np.round(np.where(ok, tau, 0)).astype(int), 0, T - 1)
            dep = self.dep_hour[lag, np.arange(n)[None, None, :]]
            ok &= np.isfinite(dep)
            feat = np.stack((np.broadcast_to(self.pair_km[None]/10, along.shape), along/5, cross/5,
                             np.where(ok, tau, 24)/24, np.broadcast_to(np.nan_to_num(self.speed[c])[:, :, None], along.shape)/5), -1)
            dv = self.device
            self._d = dict(mu=torch.as_tensor(mu, device=dv), sig=torch.as_tensor(sig, device=dv),
                           d_anchor=torch.as_tensor(d_anchor.astype(np.float32), device=dv),
                           nb_dep=torch.as_tensor(np.where(ok, dep, 0).astype(np.float32), device=dv),
                           nb_feat=torch.as_tensor(feat.astype(np.float32), device=dv),
                           nb_ok=torch.as_tensor(ok.astype(np.float32), device=dv),
                           speed=torch.as_tensor((np.nan_to_num(self.speed[c])/5).astype(np.float32), device=dv))
            yield b

    def make(self):
        return DepartureNet(self.features.shape[-1], self.dim, use_graph=self.arm != 'nograph').to(self.device)

    def forward(self, model, x, anchor):
        d = self._d
        return d['mu'] + d['sig']*model(x, d['d_anchor'], d['nb_dep'], d['nb_feat'], d['nb_ok'], d['speed'])


def cell_dir(arm, h, c, seed):
    return TRAIN/('grid' if arm == 'full' and seed == 11 else 'seeds')/f"{arm}_h{h}_d{c['dim']}_lr{c['lr']:g}_seed{seed}"


def stage_grid():
    rows = []
    for h in HORIZONS:
        for c in GRID:
            ctx = DepartureContext(h, 'full', c['dim'])
            rows.append(train_cell(ctx, cell_dir('full', h, c, 11), c['lr'], 11) | c); print(json.dumps(rows[-1]), flush=True)
            del ctx; torch.cuda.empty_cache()
    sel = {}
    for h in HORIZONS:
        b = min((r for r in rows if r['horizon_hours'] == h), key=lambda r: (round(r['validation_mae'], 4), r['dim'], r['lr']))
        sel[str(h)] = dict(dim=b['dim'], lr=b['lr'], validation_mae=b['validation_mae'])
    atomic_json(GRID_FILE, dict(rule='full arm, seed 11; lowest validation MAE (4 dp); ties to smaller model, lower LR', selected=sel, cells=rows))


def chosen():
    return {int(k): v for k, v in json.loads(GRID_FILE.read_text())['selected'].items()}


def stage_seeds(arms):
    rows = []
    for arm in arms:
        for h, c in chosen().items():
            ctx = DepartureContext(h, arm, c['dim'])
            for seed in SEEDS:
                rows.append(train_cell(ctx, cell_dir(arm, h, c, seed), c['lr'], seed) | dict(arm=arm)); print(json.dumps(rows[-1]), flush=True)
            del ctx; torch.cuda.empty_cache()
    atomic_json(RUNS/f"training_departure_seeds_{'_'.join(arms)}.json", rows)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--stage', choices=['grid', 'seeds', 'all'], default='all')
    ap.add_argument('--arms', default=','.join(ARMS)); a = ap.parse_args()
    if a.stage in ('grid', 'all'):
        stage_grid()
    if a.stage in ('seeds', 'all'):
        stage_seeds(a.arms.split(','))
