#!/usr/bin/env python3
"""Where the departure features help: DN-GBM minus LightGBM (seed ensembles, test split of the protocol) by station,
by concentration regime and by the size of the change since the issue hour. Reads saved predictions only.
  LONDON_PROTOCOL=v4_blr_bc|v4_blr|v4 python london/model/dn_breakdown.py
Writes results/protocol_<p>/dn_breakdown.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import holm, paired  # noqa: E402
from compare_backcast import load  # noqa: E402
from context import HORIZONS, PROTOCOL, RUNS, LondonContext  # noqa: E402


def main():
    out = {}
    for h in HORIZONS:
        t, s, y, A = load('lgbmdep', h); t2, s2, _, B = load('lgbm', h)
        assert np.array_equal(t, t2) and np.array_equal(s, s2)
        a, b = np.mean(A, 0), np.mean(B, 0)
        ctx = LondonContext(h, 'original', device='cpu'); pers = ctx.anchor[t - h, s]; ids = ctx.station_ids
        d = np.abs(a - y) - np.abs(b - y)
        st = []
        for k in np.unique(s):
            m = s == k
            if m.sum() < 500:
                continue
            r = paired(t[m], y[m], a[m], b[m]); r['station'] = str(ids[k]); st.append(r)
        holm(st)
        q = np.quantile(y, [1/3, 2/3, .95])
        reg = {'low (bottom third)': y < q[0], 'middle third': (y >= q[0]) & (y < q[1]), 'high (top third)': y >= q[1],
               'episode (top 5%)': y >= q[2]}
        ch = np.abs(y - pers); qc = np.quantile(ch[np.isfinite(ch)], [.5, .9])
        reg |= {'change below median': ch < qc[0], 'change median-p90': (ch >= qc[0]) & (ch < qc[1]), 'change top 10%': ch >= qc[1]}
        rg = {}
        for name, m in reg.items():
            r = paired(t[m], y[m], a[m], b[m]); r['threshold'] = None; rg[name] = r
        out[h] = dict(n=int(len(d)), diff=float(d.mean()), thresholds=dict(y_terciles=q[:2].tolist(), y_p95=float(q[2]), change_p50_p90=qc.tolist()),
                      stations=st, n_stations=len(st), stations_better=int(sum(r['diff_mae'] < 0 for r in st)),
                      stations_sig_better=int(sum(r['ci_high'] < 0 and r['p_holm'] < .05 for r in st)),
                      stations_sig_worse=int(sum(r['ci_low'] > 0 and r['p_holm'] < .05 for r in st)), regimes=rg)
        print(h, out[h]['n_stations'], out[h]['stations_better'], out[h]['stations_sig_better'], out[h]['stations_sig_worse'],
              {k: round(v['diff_mae'], 3) for k, v in rg.items()}, {k: round(v['mae_b'], 2) for k, v in rg.items()}, flush=True)
    (RUNS/'dn_breakdown.json').write_text(json.dumps(out, indent=1, default=float) + '\n')


if __name__ == '__main__':
    main()
