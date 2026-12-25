#!/usr/bin/env bash
# London backcast (docs/PROTOCOL_V4_BACKCAST.md): wait for ERA5 2019-20 and the LAQN pull, then clean, build,
# check that rebuilt 2025 validation predictions equal v4's, and score once.
set -euo pipefail
cd "$(dirname "$0")/../.."
J=london/data/pipeline/era5_backcast_jobs.json
until [ -f "$J" ] && python3 -c "import json,sys;d=json.load(open('$J'));sys.exit(0 if d and all(j['status']=='PROCESSED' for j in d.values()) else 1)"; do sleep 120; done
while ~/.local/tmuxenv/bin/tmux has-session -t laqnbc 2>/dev/null; do sleep 60; done
export PYTHONPATH=london/.deps:bangalore
(cd london/pipeline && PYTHONPATH=../.deps python3 backcast_data.py clean)
(cd london/model && LONDON_PROTOCOL=v4 python3 build_arrays_backcast.py)
export LONDON_PROTOCOL=v4_bc
python3 - <<'PY'
import sys; sys.path.insert(0, 'london/model')
import numpy as np, lightgbm as lgb
from lgbm import Data, to_ug
from lgbm_departure import dep_features
from departure import DepartureContext
from context import DATA
for h in (1, 24):
    d = Data(h, splits=('validation',)); t, s = d.pairs['validation']
    b = lgb.Booster(model_file=str(DATA/f'lgbm/h{h}_seed11.txt')); p = to_ug(d.ctx, b.predict(d.x['validation']), t, s)
    o = np.load(str(DATA).replace('_bc', '') + f'/validation_predictions/lgbm/h{h}_seed11.npz')
    dc = DepartureContext(h, 'full', 32, device='cpu'); X = np.column_stack((d.x['validation'], dep_features(dc, t, s)[0]))
    b2 = lgb.Booster(model_file=str(DATA/f'lgbm_departure/h{h}_seed11.txt')); p2 = to_ug(d.ctx, b2.predict(X), t, s)
    o2 = np.load(str(DATA).replace('_bc', '') + f'/validation_predictions/v4_lgbmdep/h{h}_seed11.npz')
    e1, e2 = float(np.abs(p - o['pred']).max()), float(np.abs(p2 - o2['pred']).max())
    print('validation reproduction', h, e1, e2, flush=True); assert e1 == 0 and e2 == 0
PY
python3 london/model/lgbm.py --split test
python3 london/model/lgbm_departure.py --split test
python3 london/model/compare_backcast.py
echo BACKCAST_LONDON_DONE
