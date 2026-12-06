"""Live, read-only view of the protocol-v2 candidates (LightGBM on CPU, attention on GPU)."""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

import pandas as pd

from attention import RUNS2, TRAIN2, V2
from context import PROTOCOL

LONDON = Path(__file__).resolve().parents[1]
TAG = 'v2' if PROTOCOL == 'v1' else PROTOCOL
LOGS = {'lgbm': LONDON/f'logs/runs/protocol_{TAG}_lgbm.log', 'attn': LONDON/f'logs/runs/protocol_{TAG}_attn.log'}
EXPECTED = {'lgbm grid': 20, 'lgbm seeds': 25, 'attn grid': 30, 'attn seeds': 20, 'attn self': 25}


def _running(pattern):
    return bool(subprocess.run(['pgrep', '-f', pattern], capture_output=True, text=True).stdout.split())


def running():
    return dict(lgbm=_running('model/lgbm.py'), attn=_running('model/train_v2.py --stage'))


def attn_done():
    rows = []
    for path in TRAIN2.glob('*/*/COMPLETE.json'):
        rec = json.loads(path.read_text()); rec['stage'] = path.parent.parent.name; rec['cell'] = path.parent.name
        rec['lookback'] = int(rec['variant'].rsplit('_L', 1)[1]); rows.append(rec)
    return pd.DataFrame(rows)


def lgbm_done():
    out = {}
    for k in ('grid', 'seeds'):
        f = RUNS2/f'lgbm_{k}.json'
        out[k] = pd.DataFrame(json.loads(f.read_text())) if f.exists() else pd.DataFrame()
    return out


def counts():
    a = attn_done(); l = lgbm_done()
    n = lambda s: int((a.stage == s).sum()) if len(a) else 0
    return {'lgbm grid': len(l['grid']), 'lgbm seeds': len(l['seeds']), 'attn grid': n('grid'), 'attn seeds': n('seeds'), 'attn self': n('self')}


def active_attn():
    live = [p for p in TRAIN2.glob('*/*/epochs.json') if not (p.parent/'COMPLETE.json').exists()]
    if not live:
        return None, []
    p = max(live, key=lambda p: p.stat().st_mtime)
    return f'{p.parent.parent.name}/{p.parent.name}', json.loads(p.read_text())


def launch_attn():
    """Start the attention campaign in the background (survives closing the notebook). Safe to call twice."""
    if running()['attn']:
        return 'already running'
    cmd = ('cd {repo} && LONDON_PROTOCOL={proto} PYTHONPATH=london/.deps:bangalore setsid nohup python -u london/model/train_v2.py --stage all '
           '>> {log} 2>&1 < /dev/null &').format(repo=LONDON.parent, log=LOGS['attn'], proto=PROTOCOL)
    subprocess.run(['bash', '-c', cmd], check=True); time.sleep(3)
    return 'started' if running()['attn'] else f"did not start; see {LOGS['attn']}"


def watch(refresh=10):
    """Progress bars for both candidates and the live validation curve of the attention fit in progress.
    Interrupt the cell to stop watching; training keeps running."""
    import matplotlib.pyplot as plt
    from IPython.display import clear_output, display
    from tqdm.auto import tqdm
    while True:
        r = running(); c = counts()
        clear_output(wait=True)
        print(f"LightGBM {'RUNNING' if r['lgbm'] else 'idle'} | attention {'RUNNING' if r['attn'] else 'idle'} | updated {time.strftime('%H:%M:%S')}")
        for k, size in EXPECTED.items():
            tqdm(total=size, initial=min(c[k], size), desc=f'{k:11s}', bar_format='{desc} {bar} {n_fmt}/{total_fmt}').close()
        cell, hist = active_attn()
        if cell and hist:
            fig, ax = plt.subplots(figsize=(7, 2.6))
            ax.plot([h['epoch'] for h in hist], [h['validation_mae'] for h in hist], marker='o')
            ax.set_title(f'Now training: {cell}'); ax.set_xlabel('epoch'); ax.set_ylabel('validation MAE (µg/m³)')
            ax.axvline(9.5, color='grey', ls=':', lw=1); fig.tight_layout(); display(fig); plt.close(fig)
        if not any(r.values()):
            print('Nothing running: finished, waiting to be started, or stopped (see logs/runs/protocol_v2_*.log).'); break
        time.sleep(refresh)
