"""Model-agnostic explainability helpers shared by the London and Bengaluru drivers.

Two complementary measures, both on held-out test windows:

1. Integrated Gradients (Captum). For one forecast (one target station), IG
   integrates the gradient of the model output along a straight path from a
   baseline input to the real input. Each input cell (hour in the lookback x
   station x channel) gets a share of f(x) - f(baseline), and the shares add up
   to that difference (completeness, checked and reported as the "delta").
   Baseline = the average training window (mean over training issue times of
   each lookback row, station and channel), so an attribution reads "how much
   this input moved the forecast away from what an ordinary window would give". Output attributed: the model's residual over the
   anchor in standardised log PM2.5 (the anchor itself is not a model input).

2. Permutation importance (in µg/m³). A channel group is replaced by the same
   group taken from other, randomly chosen issue hours (whole lookback windows,
   all stations), the 5-seed ensemble is rerun and the rise in MAE is recorded.
   This measures what the model actually relies on for accuracy and does not
   depend on gradients, so it checks the IG ranking (a faithfulness test).
   The "other stations" test keeps the target station's own inputs and swaps
   every other station's inputs, one target station at a time.

Neither measure is causal: they describe the trained models, not the atmosphere.
"""
from __future__ import annotations

import numpy as np
import torch
from captum.attr import IntegratedGradients


def lag_bins(L):
    """Hours before the issue time, binned: 0-2 h, 3-11 h, 12-23 h, 24-47 h."""
    edges = [(0, 2, '0-2 h'), (3, 11, '3-11 h'), (12, 23, '12-23 h'), (24, 47, '24-47 h')]
    ago = np.arange(L - 1, -1, -1)  # window row r is (L-1-r) hours before c
    return {name: np.flatnonzero((ago >= a) & (ago <= b)) for a, b, name in edges if ((ago >= a) & (ago <= b)).any()}


def integrated_gradients(fn, x, baseline, valid, targets, neighbours, groups, steps=32, internal=64):
    """IG for each target station j on the windows where j has a scored truth.

    fn(x) -> [B, N] residuals (z units). x [B, L, N, C]; baseline [L, N, C] (average training window); valid [B, N] bool.
    neighbours: dict j -> list of 4 nearest stations. groups: dict name -> channel indices.
    Returns totals of |attribution| by channel group, lag bin, station relation; signed channel sums; deltas.
    """
    B, L, N, C = x.shape
    bins = lag_bins(L)
    base = baseline[None].to(x)
    out = dict(group={g: 0.0 for g in groups}, lag={b: 0.0 for b in bins}, relation=dict(own=0.0, nearest4=0.0, other=0.0),
               channel_signed=np.zeros(C), channel_abs=np.zeros(C), deltas=[], n=0, total=0.0)
    for j in targets:
        rows = np.flatnonzero(valid[:, j])
        if not len(rows):
            continue
        xi = x[rows]
        ig = IntegratedGradients(lambda z, j=j: fn(z)[:, j])
        attr, delta = ig.attribute(xi, baselines=base.expand_as(xi), n_steps=steps, internal_batch_size=internal,
                                   return_convergence_delta=True, method='gausslegendre')
        a = attr.detach().double().cpu().numpy(); ab = np.abs(a)
        out['deltas'].append(np.abs(delta.detach().cpu().numpy()))
        out['n'] += len(rows); out['total'] += ab.sum()
        for g, ch in groups.items():
            out['group'][g] += ab[..., ch].sum()
        for b, r in bins.items():
            out['lag'][b] += ab[:, r].sum()
        nb = [k for k in neighbours[j] if k != j]
        other = [k for k in range(N) if k != j and k not in nb]
        out['relation']['own'] += ab[:, :, j].sum(); out['relation']['nearest4'] += ab[:, :, nb].sum(); out['relation']['other'] += ab[:, :, other].sum()
        out['channel_signed'] += a.sum((0, 1, 2)); out['channel_abs'] += ab.sum((0, 1, 2))
    # relative size of the completeness error: |sum(attr) - (f(x) - f(baseline))| vs mean |sum(attr)|
    out['deltas'] = np.concatenate(out['deltas']) if out['deltas'] else np.zeros(0)
    return out


def training_baseline(batches, max_batches=40):
    """Average input window over training issue times: [L, N, C]."""
    tot, n = None, 0
    for k, b in enumerate(batches):
        x = b[1].double().sum(0)
        tot = x if tot is None else tot + x; n += len(b[1])
        if k + 1 >= max_batches:
            break
    return (tot/n).float()


def shares(d):
    tot = sum(d.values())
    return {k: (v/tot if tot else 0.0) for k, v in d.items()}


def permutation_importance(predict_ug, x, truth, valid, groups, targets, rng_seed=2026, repeats=3, spatial=True):
    """Rise in MAE (µg/m³) when a channel group is taken from other issue hours.

    predict_ug(x) -> [B, N] ensemble prediction in µg/m³. valid [B, N] marks scored pairs (targets only).
    """
    rng = np.random.default_rng(rng_seed)
    mask = valid.copy(); keep = np.zeros(mask.shape[1], bool); keep[list(targets)] = True; mask &= keep[None]
    base = predict_ug(x); base_mae = float(np.abs(base - truth)[mask].mean())
    res = {}
    for g, ch in groups.items():
        rises = []
        for _ in range(repeats):
            p = torch.as_tensor(rng.permutation(len(x)), device=x.device)
            xp = x.clone(); xp[..., ch] = x[p][..., ch]
            rises.append(float(np.abs(predict_ug(xp) - truth)[mask].mean()) - base_mae)
        res[g] = dict(mae_rise=float(np.mean(rises)), sd=float(np.std(rises)), pct=100*float(np.mean(rises))/base_mae)
    if spatial:
        rises = []
        for _ in range(repeats):
            p = torch.as_tensor(rng.permutation(len(x)), device=x.device)
            err = []
            for j in targets:
                rows = mask[:, j]
                if not rows.any():
                    continue
                xp = x[p].clone(); xp[:, :, j] = x[:, :, j]  # own station untouched, everyone else from other hours
                err.append(np.abs(predict_ug(xp)[rows, j] - truth[rows, j]))
            rises.append(float(np.concatenate(err).mean()) - base_mae)
        res['other stations (all channels)'] = dict(mae_rise=float(np.mean(rises)), sd=float(np.std(rises)), pct=100*float(np.mean(rises))/base_mae)
    return base_mae, res


@torch.no_grad()
def gine_edge_diagnostic(model, x_last, edge_attr):
    """How much of a GINEConv message can depend on the sending station's inputs.

    GINEConv sends ReLU(h_sender + W·edge_attr). The models were trained with the raw
    distance in metres as edge_attr, so W·edge_attr can dwarf h_sender. Reports, for
    the first layer, the median size of both terms, and the share of message units
    that are zero (ReLU-off) for every sender value seen in the sample.
    x_last: [B, N, C] inputs at the issue hour.
    """
    h = model.node_encoder(x_last).reshape(-1, model.node_encoder.out_features)
    conv = model.gnn_layers[0]
    e = conv.lin(edge_attr)
    return dict(edge_attr_median=float(edge_attr.median()), edge_term_median_abs=float(e.abs().median()),
                node_term_median_abs=float(h.abs().median()), ratio=float(e.abs().median()/h.abs().median()),
                share_units_always_off=float((e < -h.max(0).values[None]).float().mean()))
