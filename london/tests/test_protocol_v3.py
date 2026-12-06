"""Protocol v3 checks: causal lag, 2021-23 statistics, scored-station masks and the 2025 lock.

Runs the model code in a subprocess with LONDON_PROTOCOL=v3 so the v1 default in this
interpreter is untouched. Skipped where the v3 arrays are not built.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'data/processed/model/protocol_v3'
ARR, FIT = DATA/'london_v3_causal_arrays.npz', DATA/'london_v3_fit.json'
pytestmark = pytest.mark.skipif(not ARR.exists(), reason='protocol v3 arrays not built on this machine')


def test_split_and_causal_lag():
    z = np.load(ARR); fit = json.loads(FIT.read_text())
    assert fit['periods']['train'][1].startswith('2023-12-31') and fit['periods']['test'][0].startswith('2025-01-01')
    k = fit['feature_names'].index('pm25_valid')
    assert np.array_equal(z['features'][1:, :, k].astype(bool), z['observed_mask'][:-1])
    times = z['times_ns'].astype('datetime64[ns]'); train = times < np.datetime64('2024-01-01')
    t2m = fit['feature_names'].index('cds_era5_temperature_2m_k_z')
    assert abs(float(z['features'][train][:, :, t2m].mean())) < 1e-3


def test_scored_stations_lock_and_windows():
    code = r'''
import sys, json, numpy as np
sys.path[:0] = ["london/model", "bangalore", "london/.deps"]
import context
assert context.PROTOCOL == "v3"
c = context.LondonContext(6, "original", device="cpu")
fit = json.loads(context.FIT.read_text())
for split in ("validation",):
    allowed = np.isin(c.station_ids, fit["scored_stations"][split])
    for index, x, y, valid, anchor, _ in c.batches(split):
        v = valid.numpy(); assert not v[:, ~allowed].any()
        assert (index - 6 - c.history + 1 >= 0).all()
if not context.SELECTION.exists():
    try:
        next(c.batches("test")); raise SystemExit("2025 not locked")
    except PermissionError:
        pass
print("ok")
'''
    env = dict(os.environ, LONDON_PROTOCOL='v3')
    r = subprocess.run([sys.executable, '-c', code], cwd=ROOT.parent, env=env, capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip().endswith('ok'), r.stderr[-2000:]
