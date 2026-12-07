"""Terrain-aware variants of the London (and Bengaluru) forecasters.

What changes, and the controls that isolate it. Three variants of the same model,
identical in size, differ only in what the terrain inputs contain:

  tscaled            no terrain: edge features are distance in km and the wind
                     component along the arc at that hour (this alone also fixes the
                     raw-metre edge input that swamped the GINEConv messages); the
                     elevation and TPI node channels are zero
  terrain            real bare-earth terrain: station ground elevation and TPI
                     (valley / hill position) as node channels; per arc and hour the
                     height difference, the ridge barrier between the stations and
                     wind x grade (positive = air pushed uphill, negative = downhill)
  terrain_shuffled   the same inputs computed after randomly reassigning terrain to
                     stations (a fixed permutation, seed 4201): realistic values,
                     wrong places. Real terrain must beat this to count.

The upwind/downwind physics is in the edge features, which change every hour:
wind_along_ij(t) > 0 means the wind at i blows towards j. wind_along x grade > 0
means that transport has to climb (slows, lifts, dilutes); < 0 means it runs
downhill (drainage, pooling). The barrier tells the model when a ridge lies in
between.
"""
from __future__ import annotations

import numpy as np
import torch
from torch import nn

from context import ARR, LondonContext
from terrain import out_path

EDGE_DIM = 5
# PyTorch 2.8's inference fast path of TransformerEncoderLayer returns NaN with a per-sample float
# attention mask [B*heads, N, N] (training mode is fine). The terrain attention needs that mask, so the
# fast path is switched off in any process that imports this module; results are otherwise identical.
torch.backends.mha.set_fastpath_enabled(False)
SHUFFLE_SEED = 4201
TERRAIN_VARIANTS = ('tscaled', 'terrain', 'terrain_shuffled')


def load_terrain(city, station_ids, variant):
    """Per-station and per-pair terrain aligned to `station_ids`, permuted for the shuffled control."""
    t = np.load(out_path(city), allow_pickle=False)
    ids = list(t['station_ids'].astype(str))
    order = np.array([ids.index(str(s)) for s in station_ids])
    out = {k: t[k][order] for k in ('z', 'tpi500', 'tpi2000')}
    out.update({k: t[k][np.ix_(order, order)] for k in ('dz', 'barrier', 'distance')})
    if variant == 'terrain_shuffled':
        p = np.random.default_rng(SHUFFLE_SEED).permutation(len(order))
        assert (p != np.arange(len(p))).any()
        out['z'], out['tpi500'], out['tpi2000'] = out['z'][p], out['tpi500'][p], out['tpi2000'][p]
        out['dz'] = out['z'][None, :] - out['z'][:, None]
        out['barrier'] = out['barrier'][np.ix_(p, p)]  # the ridge between two other stations
    with np.errstate(divide='ignore', invalid='ignore'):
        out['grade'] = np.where(out['distance'] > 0, out['dz']/out['distance'], 0.0)
    return out


def node_channels(terrain, variant):
    """[N, 3]: ground elevation z-score, TPI 500 m and TPI 2 km (scaled), zero for tscaled."""
    if variant == 'tscaled':
        return np.zeros((len(terrain['z']), 3), np.float32)
    z = terrain['z']
    return np.stack(((z - z.mean())/max(z.std(), 1.0), terrain['tpi500']/10, terrain['tpi2000']/10), -1).astype(np.float32)


def static_edge(terrain, src, dst, variant):
    """[E, 4]: distance km, dz/50 m, barrier/20 m, grade x 100 (terrain parts zero for tscaled)."""
    dist = terrain['distance'][src, dst]/1000
    if variant == 'tscaled':
        z = np.zeros_like(dist)
        return np.stack((dist, z, z, z), -1).astype(np.float32)
    return np.stack((dist, terrain['dz'][src, dst]/50, terrain['barrier'][src, dst]/20,
                     terrain['grade'][src, dst]*100), -1).astype(np.float32)


def edge_sequence(static, wind_along_window):
    """static [E,4], wind [B,T,E] (m/s along the arc) -> [B,T,E,5] float32 tensor-ready array."""
    w = wind_along_window/5.0
    b, t, e = w.shape
    out = np.empty((b, t, e, EDGE_DIM), np.float32)
    out[..., 0] = static[None, None, :, 0]
    out[..., 1] = w
    out[..., 2] = static[None, None, :, 1]
    out[..., 3] = static[None, None, :, 2]
    out[..., 4] = w*static[None, None, :, 3]  # wind x grade: >0 uphill transport, <0 downhill
    return out


def edge_sequence_torch(static, wind_window):
    """GPU version of edge_sequence: static [E,4] tensor, wind [B,T,E] tensor -> [B,T,E,5] (same values)."""
    w = wind_window/5.0
    st = static[None, None].expand(*w.shape, 4)
    return torch.stack((st[..., 0], w, st[..., 1], st[..., 2], w*st[..., 3]), -1)


class TerrainSTPIGNN(nn.Module):
    """The Bengaluru/London ST-PIGNN (GINEConv x2 + GRU) with hour-varying edge features [B,T,E,D]."""

    def __init__(self, base):
        super().__init__()
        self.base = base

    def forward(self, x_seq, edge_index, edge_seq):
        m = self.base
        bsz, seq_len, n, _ = x_seq.shape
        ei = m._expand_edge_index_for_batch(edge_index, n, bsz)
        steps = []
        for t in range(seq_len):
            h = m.node_encoder(x_seq[:, t]).reshape(bsz*n, -1)
            ea = edge_seq[:, t].reshape(bsz*edge_index.shape[1], -1)  # batch-major, matching ei
            for conv, norm in zip(m.gnn_layers, m.norms):
                r = h; h = m.dropout(torch.relu(norm(conv(h, ei, ea)))) + r
            steps.append(h.reshape(bsz, n, -1))
        seq = torch.stack(steps, 1).permute(0, 2, 1, 3).reshape(bsz*n, seq_len, -1)
        out, _ = m.gru(seq)
        return m.head(m.dropout(out[:, -1])).reshape(bsz, n)


def make_terrain_stpignn(inputs, hidden):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'bangalore'))
    from gnn.model import STPIGNN
    return TerrainSTPIGNN(STPIGNN(inputs, EDGE_DIM, hidden, hidden, gnn_layers=2))


ELEV_CHANNEL_LONDON = 15


class LondonTerrainContext(LondonContext):
    """London v3 ST-PIGNN context with terrain node channels and hour-varying terrain edges."""

    def __init__(self, horizon, variant, device=None):
        assert variant in TERRAIN_VARIANTS
        super().__init__(horizon, 'original', device=device)
        self.variant = variant
        self.terrain = load_terrain('london', self.station_ids, variant)
        names = self.fit['feature_names']
        assert names[ELEV_CHANNEL_LONDON] == 'elevation_z', names
        nodes = node_channels(self.terrain, variant)
        self.features[:, :, ELEV_CHANNEL_LONDON] = nodes[None, :, 0]  # bare-earth replaces the DSM channel
        self.features = np.ascontiguousarray(np.concatenate(
            (self.features, np.broadcast_to(nodes[None, :, 1:], (len(self.times), self.n, 2))), -1), dtype=np.float32)
        src, dst = self.edge_np
        self.static_edge = static_edge(self.terrain, src, dst, variant)
        self._edge_seq = None

    def batches(self, name, shuffle_seed=None):
        if not hasattr(self, '_wind_t'):  # built once on the device; per batch only an index (CPU-bound otherwise)
            self._wind_t = torch.as_tensor(self.wind_along, device=self.device)
            self._static_t = torch.as_tensor(self.static_edge, device=self.device)
        for b in super().batches(name, shuffle_seed):
            cutoff = b[0] - self.horizon
            window = torch.as_tensor(cutoff[:, None] - np.arange(self.history - 1, -1, -1)[None, :], device=self.device)
            self._edge_seq = edge_sequence_torch(self._static_t, self._wind_t[window])
            yield b

    def make(self):
        return make_terrain_stpignn(self.features.shape[-1], int(self.cfg['neural_hidden_dim'])).to(self.device)

    def forward(self, model, x, anchor):
        anchor_z = (torch.log1p(anchor.clamp_min(0)) - self.mu)/self.sd
        return model(x, self.edge_index, self._edge_seq) + anchor_z


# ------------------------------------------------------------------ attention with a terrain pair bias
class PairBias(nn.Module):
    """Per-head additive attention bias from pair features; starts at zero (= the base model)."""

    def __init__(self, heads, dim=EDGE_DIM, hidden=16):
        super().__init__()
        self.mlp = nn.Sequential(nn.Linear(dim, hidden), nn.GELU(), nn.Linear(hidden, heads))
        nn.init.zeros_(self.mlp[-1].weight); nn.init.zeros_(self.mlp[-1].bias)
        self.heads = heads

    def forward(self, pair):  # pair [B, N, N, D] (receiver, attended)
        b, n = pair.shape[:2]
        return self.mlp(pair).permute(0, 3, 1, 2).reshape(b*self.heads, n, n)


def make_terrain_attention(in_channels, n, dim):
    from attention import STAttention

    class TerrainAttention(STAttention):
        def __init__(self):
            super().__init__(in_channels, n, dim)
            self.bias = PairBias(self.spatial[0].self_attn.num_heads)

        def forward(self, x, pair=None, _unused=None):
            h = self.encode(x); mask = self.bias(pair)
            for layer in self.spatial:
                h = layer(h, src_mask=mask)
            return self.head(h).squeeze(-1)

    return TerrainAttention()


class AttentionTerrainContext(LondonContext):
    """Attention model (chosen lookback) with node terrain channels and an all-pairs terrain/wind bias."""

    def __init__(self, horizon, lookback, variant, device=None):
        assert variant in TERRAIN_VARIANTS
        super().__init__(horizon, 'original', device=device, history=lookback)
        self.variant = f'attn_{variant}_L{lookback}'; self.tvariant = variant
        self.terrain = load_terrain('london', self.station_ids, variant)
        nodes = node_channels(self.terrain, variant)
        self.features[:, :, ELEV_CHANNEL_LONDON] = nodes[None, :, 0]
        self.features = np.ascontiguousarray(np.concatenate(
            (self.features, np.broadcast_to(nodes[None, :, 1:], (len(self.times), self.n, 2))), -1), dtype=np.float32)
        z = np.load(ARR); u, v = z['wind_u'], z['wind_v']
        self.speed = np.hypot(u, v).astype(np.float32)
        self.towards = np.where(self.speed > 0, np.arctan2(u, v), np.nan)
        n = self.n; j, i = np.meshgrid(np.arange(n), np.arange(n))  # i receives, j is attended (source)
        delta = self.xy[i] - self.xy[j]
        self.pair_bearing = np.arctan2(delta[..., 0], delta[..., 1])  # direction source j -> receiver i
        st = static_edge(self.terrain, j.ravel(), i.ravel(), variant).reshape(n, n, 4)
        st[np.arange(n), np.arange(n)] = 0
        st[..., 0] /= 10  # all pairs span up to ~40 km: tens of km keep the bias MLP inputs O(1)
        self.pair_static = st
        self._pair = None

    def batches(self, name, shuffle_seed=None):
        for b in super().batches(name, shuffle_seed):
            c = b[0] - self.horizon
            spd, to = self.speed[c], self.towards[c]  # [B, N] at the source station
            along = np.nan_to_num(spd[:, None, :]*np.cos(to[:, None, :] - self.pair_bearing[None]), nan=0.0)/5.0
            n = self.n; along[:, np.arange(n), np.arange(n)] = 0
            p = np.empty((len(c), n, n, EDGE_DIM), np.float32)
            p[..., 0] = self.pair_static[None, ..., 0]; p[..., 1] = along
            p[..., 2] = self.pair_static[None, ..., 1]; p[..., 3] = self.pair_static[None, ..., 2]
            p[..., 4] = along*self.pair_static[None, ..., 3]
            self._pair = torch.as_tensor(p, device=self.device)
            yield b

    def make(self):
        return make_terrain_attention(self.features.shape[-1], self.n, int(self.cfg['neural_hidden_dim'])).to(self.device)

    def forward(self, model, x, anchor):
        anchor_z = (torch.log1p(anchor.clamp_min(0)) - self.mu)/self.sd
        return model(x, self._pair) + anchor_z
