"""Published spatio-temporal GNN baselines for protocol v4: DCRNN and Graph WaveNet.

Both are compact re-implementations of the published architectures with their published default sizes, fed the
same inputs, anchor (persistence) residual, training loop and seeds as every other protocol-v4 model:

  DCRNN (Li et al., ICLR 2018): diffusion convolution (forward and backward random walks, K = 2) inside GRU
      cells; a 2-layer encoder over the 12-hour input and a 2-layer decoder unrolled to the horizon, feeding its
      own output back. 64 hidden units.
  Graph WaveNet (Wu et al., IJCAI 2019): gated dilated temporal convolutions (4 blocks x 2 layers, kernel 2,
      dilations 1 and 2) with graph convolution over the forward/backward transition matrices plus a learned
      adaptive adjacency; residual 32, dilation 32, skip 256, end 512 channels.

The graph is the DCRNN road-network recipe applied to stations: w_ij = exp(-d_ij^2 / sigma^2) with sigma the
standard deviation of all pairwise distances, set to 0 below 0.1. The models keep the call signature
model(x, edge_index, edge_distance) of the v1 loop and ignore the last two arguments.
"""
from __future__ import annotations

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from context import LondonContext


def gaussian_adjacency(xy):
    d = np.linalg.norm(xy[:, None] - xy[None], axis=-1)
    sigma = d[np.triu_indices(len(d), 1)].std()
    w = np.exp(-(d/sigma)**2)
    w[w < 0.1] = 0
    return w


def transitions(w):
    """Random-walk transition matrices (forward and backward), as torch tensors [N, N]."""
    fwd = w/np.maximum(w.sum(1, keepdims=True), 1e-9)
    bwd = w.T/np.maximum(w.T.sum(1, keepdims=True), 1e-9)
    return [torch.as_tensor(a, dtype=torch.float32) for a in (fwd, bwd)]


# ------------------------------------------------------------------------------------------------ DCRNN
class DiffusionConv(nn.Module):
    def __init__(self, cin, cout, n_supports=2, k=2):
        super().__init__()
        self.k = k
        self.lin = nn.Linear(cin*(1 + n_supports*k), cout)

    def forward(self, x, supports):  # x [B, N, C]
        out = [x]
        for a in supports:
            x1 = torch.einsum('ij,bjc->bic', a, x); out.append(x1)
            for _ in range(2, self.k + 1):
                x2 = 2*torch.einsum('ij,bjc->bic', a, x1) - x; out.append(x2); x, x1 = x1, x2
            x = out[0]
        return self.lin(torch.cat(out, -1))


class DCGRUCell(nn.Module):
    def __init__(self, cin, hidden):
        super().__init__()
        self.gates = DiffusionConv(cin + hidden, 2*hidden)
        self.cand = DiffusionConv(cin + hidden, hidden)
        self.hidden = hidden

    def forward(self, x, h, supports):
        r, u = torch.sigmoid(self.gates(torch.cat((x, h), -1), supports)).chunk(2, -1)
        c = torch.tanh(self.cand(torch.cat((x, r*h), -1), supports))
        return u*h + (1 - u)*c


class DCRNN(nn.Module):
    def __init__(self, cin, supports, horizon, hidden=64, layers=2):
        super().__init__()
        for i, s in enumerate(supports):
            self.register_buffer(f'support{i}', s, persistent=False)
        self.n_sup, self.horizon, self.hidden = len(supports), horizon, hidden
        self.enc = nn.ModuleList(DCGRUCell(cin if i == 0 else hidden, hidden) for i in range(layers))
        self.dec = nn.ModuleList(DCGRUCell(1 if i == 0 else hidden, hidden) for i in range(layers))
        self.out = nn.Linear(hidden, 1)
        nn.init.zeros_(self.out.weight); nn.init.zeros_(self.out.bias)

    def forward(self, x, edge_index=None, edge_distance=None):
        sup = [getattr(self, f'support{i}') for i in range(self.n_sup)]
        b, t, n, _ = x.shape
        hs = [x.new_zeros(b, n, self.hidden) for _ in self.enc]
        for step in range(t):
            inp = x[:, step]
            for i, cell in enumerate(self.enc):
                hs[i] = cell(inp, hs[i], sup); inp = hs[i]
        y = x.new_zeros(b, n, 1)
        for _ in range(self.horizon):
            inp = y
            for i, cell in enumerate(self.dec):
                hs[i] = cell(inp, hs[i], sup); inp = hs[i]
            y = self.out(inp)
        return y.squeeze(-1)


# ------------------------------------------------------------------------------------------------ Graph WaveNet
class GraphConv(nn.Module):
    def __init__(self, cin, cout, n_supports, order=2, dropout=0.3):
        super().__init__()
        self.order, self.dropout = order, dropout
        self.mlp = nn.Conv2d(cin*(n_supports*order + 1), cout, 1)

    def forward(self, x, supports):  # x [B, C, N, T]
        out = [x]
        for a in supports:
            x1 = torch.einsum('bcvt,wv->bcwt', x, a); out.append(x1)
            for _ in range(2, self.order + 1):
                x1 = torch.einsum('bcvt,wv->bcwt', x1, a); out.append(x1)
        return F.dropout(self.mlp(torch.cat(out, 1)), self.dropout, self.training)


class GraphWaveNet(nn.Module):
    def __init__(self, cin, n, supports, residual=32, dilation=32, skip=256, end=512, blocks=4, layers=2, kernel=2):
        super().__init__()
        for i, s in enumerate(supports):
            self.register_buffer(f'support{i}', s, persistent=False)
        self.n_sup = len(supports)
        self.nodevec1 = nn.Parameter(torch.randn(n, 10)); self.nodevec2 = nn.Parameter(torch.randn(10, n))
        self.start = nn.Conv2d(cin, residual, 1)
        self.filt, self.gate, self.skipc, self.gconv, self.bn = (nn.ModuleList() for _ in range(5))
        self.receptive = 1
        for _ in range(blocks):
            d, extra = 1, kernel - 1
            for _ in range(layers):
                self.filt.append(nn.Conv2d(residual, dilation, (1, kernel), dilation=d))
                self.gate.append(nn.Conv2d(residual, dilation, (1, kernel), dilation=d))
                self.skipc.append(nn.Conv2d(dilation, skip, 1))
                self.gconv.append(GraphConv(dilation, residual, self.n_sup + 1))
                self.bn.append(nn.BatchNorm2d(residual))
                self.receptive += extra; d *= 2; extra *= 2
        self.end1 = nn.Conv2d(skip, end, 1); self.end2 = nn.Conv2d(end, 1, 1)
        nn.init.zeros_(self.end2.weight); nn.init.zeros_(self.end2.bias)

    def forward(self, x, edge_index=None, edge_distance=None):
        x = x.permute(0, 3, 2, 1)  # [B, C, N, T]
        if x.shape[-1] < self.receptive:
            x = F.pad(x, (self.receptive - x.shape[-1], 0))
        adp = F.softmax(F.relu(self.nodevec1 @ self.nodevec2), dim=1)
        sup = [getattr(self, f'support{i}') for i in range(self.n_sup)] + [adp]
        x = self.start(x); skip = 0
        for i in range(len(self.filt)):
            res = x
            h = torch.tanh(self.filt[i](x))*torch.sigmoid(self.gate[i](x))
            s = self.skipc[i](h)
            skip = s + (skip[..., -s.shape[-1]:] if torch.is_tensor(skip) else 0)
            x = self.gconv[i](h, sup) + res[..., -h.shape[-1]:]
            x = self.bn[i](x)
        y = self.end2(F.relu(self.end1(F.relu(skip))))  # [B, 1, N, T']
        return y[:, 0, :, -1]


class STBaselineContext(LondonContext):
    """v1 inputs (12 h window, daily lag) with DCRNN or Graph WaveNet."""

    def __init__(self, horizon, arch, device=None):
        assert arch in ('dcrnn', 'gwnet')
        super().__init__(horizon, 'lag24', device=device, history=12)
        self.arch = arch; self.variant = f'{arch}_lag24'
        self.supports = transitions(gaussian_adjacency(self.xy))

    def make(self):
        sup = [s.to(self.device) for s in self.supports]
        cin = self.features.shape[-1]
        model = DCRNN(cin, sup, self.horizon) if self.arch == 'dcrnn' else GraphWaveNet(cin, self.n, sup)
        return model.to(self.device)
