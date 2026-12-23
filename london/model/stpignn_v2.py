"""ST-PIGNN v2: the journal model (docs/PROTOCOL_V4.md).

What v1 got wrong, and what v2 changes:
  1. v1's graph layers received raw distances in metres, which swamped the messages, so the
     graph carried no neighbour information (explainability, Dec 2026). v2 gives every message
     physically scaled transport features: distance in tens of km, the hourly wind component
     along the source -> receiver direction, the crosswind, and the advection time (how many
     hours air would take to cover the distance at that wind).
  2. v1 saw only 12 hours. v2 reads 24 or 48 hours, plus causal summaries LightGBM found
     useful: rolling 6/24/168 h station means, the network mean, PM2.5 24 h before the target
     (daily lag), and the station's training-period mean for the target hour of day.
  3. v1 mixed stations only through a fixed 4-nearest-neighbour graph. v2 keeps that local
     graph (the "upwind neighbours" message passing, with the scaled transport features), and
     adds attention over all stations whose weights are biased by the same transport features.
     So a station can listen to any upwind station, more strongly when the air is on its way.
  4. Physics: the wind-direction ordering penalty of v1 remains available (lambda chosen on
     validation), and the transport bias is a physical prior on who can influence whom.

The output is the change from the last observed PM2.5 (anchor), as in v1. The head starts at
zero, so an untrained model is exactly persistence. Stations, inputs, splits, seeds, training
loop and statistics are those of protocol v4.
"""
from __future__ import annotations

import numpy as np
import torch
from torch import nn

from context import LondonContext

torch.backends.mha.set_fastpath_enabled(False)  # the PyTorch 2.8 fast path returns NaN with 3-D float masks

PAIR_DIM = 6  # d/10km, log1p(d km), along/5, cross/5, advection time/24 h, self flag
EDGE_DIM = 3  # d/10km, along/5, advection time/24 h
EXTRA = ['pm25_mean6', 'pm25_mean24', 'pm25_mean168', 'pm25_frac168', 'network_mean', 'network_frac', 'clim_target_hour']


def _advection(d_km, along):
    """Hours for air to travel d_km at the along-wind speed (m/s); 1.0 (= 24 h or more) when it does not come this way."""
    hours = np.where(along > 0.1, d_km/np.maximum(along*3.6, 1e-3), 24.0)
    return np.clip(hours, 0, 24)/24.0


class LocalTransport(nn.Module):
    """One message-passing layer on the k-NN graph: m_ij = MLP([h_j, e_ij]), summed at the receiver i."""

    def __init__(self, dim, edge_dim=EDGE_DIM):
        super().__init__()
        self.msg = nn.Sequential(nn.Linear(dim + edge_dim, dim), nn.GELU(), nn.Linear(dim, dim))
        self.upd = nn.Sequential(nn.LayerNorm(dim), nn.Linear(dim, dim), nn.GELU(), nn.Linear(dim, dim))
        self.norm = nn.LayerNorm(dim)

    def forward(self, h, src, dst, e):  # h [B,N,D], e [B,E,edge_dim]
        m = self.msg(torch.cat((h[:, src], e), -1))
        agg = torch.zeros_like(h).index_add_(1, dst, m)
        deg = torch.zeros(h.shape[1], device=h.device).index_add_(0, dst, torch.ones_like(dst, dtype=h.dtype)).clamp_min(1)
        return h + self.upd(self.norm(h + agg/deg[None, :, None]))


class STPIGNN2(nn.Module):
    def __init__(self, cin, n, src, dst, dim=64, heads=4, local_layers=1, attn_layers=2, dropout=0.1, use_attention=True):
        super().__init__()
        self.inp = nn.Linear(cin, dim)
        self.station = nn.Embedding(n, dim)
        self.gru = nn.GRU(dim, dim, batch_first=True)
        self.register_buffer('src', torch.as_tensor(src, dtype=torch.long), persistent=False)
        self.register_buffer('dst', torch.as_tensor(dst, dtype=torch.long), persistent=False)
        self.local = nn.ModuleList(LocalTransport(dim) for _ in range(local_layers))
        self.use_attention = use_attention
        self.heads = heads
        self.bias = nn.Sequential(nn.Linear(PAIR_DIM, 32), nn.GELU(), nn.Linear(32, heads))
        self.attn = nn.ModuleList(nn.TransformerEncoderLayer(dim, heads, 2*dim, dropout, batch_first=True, norm_first=True)
                                  for _ in range(attn_layers if use_attention else 0))
        self.head = nn.Sequential(nn.LayerNorm(dim), nn.Linear(dim, dim), nn.GELU(), nn.Linear(dim, 1))
        nn.init.zeros_(self.head[-1].weight); nn.init.zeros_(self.head[-1].bias)

    def encode(self, x):
        b, l, n, _ = x.shape
        h = self.inp(x) + self.station.weight[None, None]
        _, last = self.gru(h.permute(0, 2, 1, 3).reshape(b*n, l, -1))
        return last[-1].view(b, n, -1)

    def attention_bias(self, pair):  # pair [B, N(receiver), N(source), PAIR_DIM]
        b, n = pair.shape[:2]
        return self.bias(pair).permute(0, 3, 1, 2).reshape(b*self.heads, n, n)

    def forward(self, x, edge_feat, pair):
        h = self.encode(x)
        for layer in self.local:
            h = layer(h, self.src, self.dst, edge_feat)
        if self.use_attention:
            mask = self.attention_bias(pair)
            for layer in self.attn:
                h = layer(h, src_mask=mask)
        return self.head(h).squeeze(-1)


class V2Context(LondonContext):
    """Protocol-v4 data with daily lag, LightGBM-style causal summaries and transport features."""

    def __init__(self, horizon, lookback, use_attention=True, device=None):
        super().__init__(horizon, 'lag24', device=device, history=lookback)
        self.lookback, self.use_attention = lookback, use_attention
        self.variant = f"v2_L{lookback}" + ('' if use_attention else '_local')
        self.features = np.ascontiguousarray(np.concatenate((self.features, self._extra()), -1), dtype=np.float32)
        z = np.load(self._arr())
        u, v = z['wind_u'], z['wind_v']
        self.speed = np.hypot(u, v).astype(np.float32)
        self.towards = np.where(self.speed > 0, np.arctan2(u, v), np.nan)
        n = self.n
        i, j = np.meshgrid(np.arange(n), np.arange(n), indexing='ij')  # i receives, j sends
        delta = self.xy[i] - self.xy[j]
        self.pair_km = np.linalg.norm(delta, axis=-1)/1000.0
        self.pair_bearing = np.arctan2(delta[..., 0], delta[..., 1])  # direction j -> i
        src, dst = self.edge_np
        self.edge_km = self.edge_length/1000.0
        self.edge_bearing = self.bearing  # src -> dst, from LondonContext._wind
        self._edge = self._pair = None

    @staticmethod
    def _arr():
        from context import ARR
        return ARR

    def _extra(self):
        """Causal per-row summaries. Row t of the pollutant channels already holds hour t-1, so every
        summary at row t uses measurements from hours <= t-1 only."""
        F = self.features
        val = np.where(F[..., 1] > 0, F[..., 0], 0.0).astype(np.float64)
        ok = (F[..., 1] > 0).astype(np.float64)
        cv = np.concatenate((np.zeros((1, self.n)), np.cumsum(val, 0)))
        co = np.concatenate((np.zeros((1, self.n)), np.cumsum(ok, 0)))
        T = len(F); t = np.arange(T)
        out = []
        for w in (6, 24, 168):
            lo = np.maximum(t + 1 - w, 0)
            s = cv[t + 1] - cv[lo]; c = co[t + 1] - co[lo]
            out.append(np.where(c > 0, s/np.maximum(c, 1), 0.0))
            if w == 168:
                out.append(c/w)
        cnt = ok.sum(1, keepdims=True)
        net = np.where(cnt > 0, val.sum(1, keepdims=True)/np.maximum(cnt, 1), 0.0)
        out += [np.broadcast_to(net, (T, self.n)), np.broadcast_to(cnt/self.n, (T, self.n))]
        # station x hour-of-day mean of the standardised target over the training period, looked up at the
        # target hour (t + horizon): a calendar fact known when the forecast is issued
        y = (np.log1p(np.clip(np.nan_to_num(self.y, nan=0.0), 0, None)) - self.mu)/self.sd
        obs = self.observed & self.train_period[:, None]
        hour = self.times.hour.to_numpy()
        clim = np.zeros((24, self.n))
        for hh in range(24):
            m = obs & (hour == hh)[:, None]
            clim[hh] = np.where(m.sum(0) > 0, (y*m).sum(0)/np.maximum(m.sum(0), 1), 0.0)
        out.append(clim[(hour + self.horizon) % 24])
        return np.stack(out, -1).astype(np.float32)

    def batches(self, name, shuffle_seed=None):
        n = self.n
        for b in super().batches(name, shuffle_seed):
            c = b[0] - self.horizon
            spd, to = self.speed[c], self.towards[c]  # [B, N]
            # local edges: wind at the source station, projected on source -> receiver
            src, dst = self.edge_np
            ang = to[:, src] - self.edge_bearing[None, :]
            along = np.nan_to_num(spd[:, src]*np.cos(ang), nan=0.0)
            e = np.stack((np.broadcast_to(self.edge_km/10, along.shape), along/5, _advection(self.edge_km[None], along)), -1)
            self._edge = torch.as_tensor(e.astype(np.float32), device=self.device)
            if self.use_attention:
                ang = to[:, None, :] - self.pair_bearing[None]  # source j's wind on j -> i
                along = np.nan_to_num(spd[:, None, :]*np.cos(ang), nan=0.0)
                cross = np.nan_to_num(spd[:, None, :]*np.sin(ang), nan=0.0)
                p = np.empty((len(c), n, n, PAIR_DIM), np.float32)
                p[..., 0] = self.pair_km[None]/10; p[..., 1] = np.log1p(self.pair_km)[None]
                p[..., 2] = along/5; p[..., 3] = cross/5; p[..., 4] = _advection(self.pair_km[None], along)
                p[..., 5] = np.eye(n)[None]
                diag = np.arange(n); p[:, diag, diag, 2:5] = 0
                self._pair = torch.as_tensor(p, device=self.device)
            yield b

    def make(self):
        return STPIGNN2(self.features.shape[-1], self.n, self.edge_np[0], self.edge_np[1], int(self.cfg['neural_hidden_dim']),
                        use_attention=self.use_attention).to(self.device)

    def forward(self, model, x, anchor):
        anchor_z = (torch.log1p(anchor.clamp_min(0)) - self.mu)/self.sd
        return model(x, self._edge, self._pair) + anchor_z
