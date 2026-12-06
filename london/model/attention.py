"""Protocol-v2 candidate C2: spatio-temporal attention over all 21 stations.

How it works, for one forecast issued at hour c:
  1. Each station's lookback window x[c-L+1 .. c] (same 21 channels as v1) is
     projected to 64 dimensions and given a learned station embedding, so the
     network knows which station it is looking at.
  2. A GRU shared by all stations reads the window hour by hour and keeps its
     last state: one 64-number summary per station.
  3. Two transformer layers let every station attend to every other station
     (4 heads). The attention weights are learned from data and can change with
     the situation, unlike v1's fixed 4-nearest-neighbour graph. With
     `self_only=True` each station can attend only to itself (the control).
  4. A small head predicts the change in log PM2.5 relative to the last
     observed value (the anchor). Its last layer starts at zero, so an untrained
     model is exactly persistence and training has to earn every improvement.

The class keeps v1's call signature model(x, edge_index, edge_distance) so the
v1 training loop (train.train_cell) and evaluation run unchanged; the graph
arguments are ignored.
"""
from __future__ import annotations

import json
from pathlib import Path

import torch
from torch import nn

from context import DATA, PROTOCOL, RUNS, SELECTION, LondonContext

LONDON = Path(__file__).resolve().parents[1]
if PROTOCOL == 'v1':  # protocol v2 ran on the v1 arrays and kept its own folders
    V2, RUNS2 = LONDON/'data/processed/model/protocol_v2', LONDON/'results/protocol_v2'
    SELECTION2 = RUNS2/'VALIDATION_SELECTION.json'; TRAIN2 = V2/'training'
else:  # v3 and later: one folder per protocol; attention cells kept apart from the GINEConv-GRU cells
    V2, RUNS2, SELECTION2, TRAIN2 = DATA, RUNS, SELECTION, DATA/'training_attn'


class STAttention(nn.Module):
    def __init__(self, in_channels, n_stations, dim=64, heads=4, layers=2, dropout=0.1, self_only=False):
        super().__init__()
        self.inp = nn.Linear(in_channels, dim)
        self.station = nn.Embedding(n_stations, dim)
        self.gru = nn.GRU(dim, dim, batch_first=True)
        self.spatial = nn.ModuleList(nn.TransformerEncoderLayer(dim, heads, 2*dim, dropout, batch_first=True, norm_first=True)
                                     for _ in range(layers))
        self.head = nn.Sequential(nn.LayerNorm(dim), nn.Linear(dim, dim), nn.GELU(), nn.Linear(dim, 1))
        nn.init.zeros_(self.head[-1].weight); nn.init.zeros_(self.head[-1].bias)
        # True = not allowed to attend. Self-only leaves just the diagonal open.
        mask = ~torch.eye(n_stations, dtype=torch.bool) if self_only else torch.zeros(n_stations, n_stations, dtype=torch.bool)
        self.register_buffer('attn_mask', mask, persistent=False)

    def encode(self, x):
        b, l, n, _ = x.shape
        h = self.inp(x) + self.station.weight[None, None]
        _, last = self.gru(h.permute(0, 2, 1, 3).reshape(b*n, l, -1))
        return last[-1].view(b, n, -1)

    def forward(self, x, edge_index=None, edge_distance=None):
        h = self.encode(x)
        for layer in self.spatial:
            h = layer(h, src_mask=self.attn_mask)
        return self.head(h).squeeze(-1)

    @torch.no_grad()
    def attention_weights(self, x):
        """Mean attention (over heads) of the first spatial layer: [batch, receiving station, attended station]."""
        h = self.encode(x); layer = self.spatial[0]
        _, w = layer.self_attn(layer.norm1(h), layer.norm1(h), layer.norm1(h), attn_mask=self.attn_mask,
                               need_weights=True, average_attn_weights=True)
        return w


class AttentionContext(LondonContext):
    """v1 data and causal batching, with an L-hour lookback and the attention model."""

    def __init__(self, horizon, lookback, self_only=False, device=None):
        super().__init__(horizon, 'original', device=device, history=lookback)
        self.self_only = self_only
        self.variant = f"attn{'_self' if self_only else ''}_L{lookback}"

    def make(self):
        return STAttention(self.features.shape[-1], self.n, int(self.cfg['neural_hidden_dim']), self_only=self.self_only).to(self.device)

    def batches(self, name, shuffle_seed=None):
        if name == 'test' and not SELECTION2.exists():
            raise PermissionError(f'test is locked until {SELECTION2} is committed')
        return super().batches(name, shuffle_seed)


def load_selection():
    return json.loads(SELECTION2.read_text())
