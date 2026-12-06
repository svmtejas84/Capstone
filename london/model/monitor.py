"""Live, read-only view of the London protocol-v1 training campaign (for notebooks)."""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

import pandas as pd

from context import DATA, PROTOCOL

LONDON=Path(__file__).resolve().parents[1]
TRAIN=DATA/'training'
LOG=LONDON/f'logs/runs/protocol_{PROTOCOL}_training.log'
STAGES={'lr':20,'graph':75,'lag':25,'cross':10,'fairness':90}


def completed():
    rows=[]
    for path in TRAIN.glob('*/*/COMPLETE.json'):
        rec=json.loads(path.read_text());rec['stage']=path.parent.parent.name;rec['cell']=path.parent.name
        rows.append(rec)
    return pd.DataFrame(rows)


def active_cell():
    """The cell with the most recently updated epoch log that has not completed."""
    live=[p for p in TRAIN.glob('*/*/epochs.json') if not (p.parent/'COMPLETE.json').exists()]
    if not live:return None,[]
    path=max(live,key=lambda p:p.stat().st_mtime)
    return f'{path.parent.parent.name}/{path.parent.name}',json.loads(path.read_text())


def running():
    out=subprocess.run(['pgrep','-f','model/train.py --stage'],capture_output=True,text=True).stdout.split()
    return bool(out)


def gpu():
    try:
        q=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,memory.total','--format=csv,noheader,nounits'],
                         capture_output=True,text=True,timeout=10).stdout.strip().split(', ')
        return f'GPU {q[0]}% busy, {int(q[1])/1024:.1f}/{int(q[2])/1024:.0f} GiB'
    except Exception:
        return 'GPU status unavailable'


def launch():
    """Start the campaign in the background (survives closing the notebook). Safe to call twice."""
    if running():
        return 'already running'
    cmd=('cd {repo} && LONDON_PROTOCOL={proto} PYTHONPATH=london/.deps:bangalore setsid nohup python -u london/model/train.py --stage all '
         '>> {log} 2>&1 < /dev/null &').format(repo=LONDON.parent,log=LOG,proto=PROTOCOL)
    subprocess.run(['bash','-c',cmd],check=True)
    time.sleep(3)
    return 'started' if running() else f'did not start; see {LOG}'


def watch(refresh=10,stop_when_idle=True):
    """Live progress: tqdm bars per stage, the active cell's validation curve, and GPU load.
    Interrupt the cell (stop button) to stop watching; training keeps running."""
    import matplotlib.pyplot as plt
    from IPython.display import clear_output, display
    from tqdm.auto import tqdm
    started=time.time()
    while True:
        done=completed()
        clear_output(wait=True)
        total=sum(STAGES.values());n=len(done)
        rate=None
        if n>1 and 'elapsed_seconds' in done:
            rate=done.elapsed_seconds.median()
        eta=f'~{(total-n)*rate/3600:.1f} h left at {rate:.0f} s/fit' if rate else 'estimating...'
        print(f"Training {'RUNNING' if running() else 'NOT RUNNING'} | {gpu()} | {eta} | updated {time.strftime('%H:%M:%S')}")
        for stage,size in STAGES.items():
            k=int((done.stage==stage).sum()) if n else 0
            bar=tqdm(total=size,initial=k,desc=f'{stage:9s}',bar_format='{desc} {bar} {n_fmt}/{total_fmt}',leave=True)
            bar.close()
        cell,hist=active_cell()
        if cell and hist:
            fig,ax=plt.subplots(figsize=(7,2.6))
            ax.plot([h['epoch'] for h in hist],[h['validation_mae'] for h in hist],marker='o')
            ax.set_title(f'Now training: {cell}');ax.set_xlabel('epoch');ax.set_ylabel('validation MAE (µg/m³)')
            ax.axvline(9.5,color='grey',ls=':',lw=1);fig.tight_layout();display(fig);plt.close(fig)
        if n:
            show=done.sort_values('elapsed_seconds').tail(0)
            last=done.assign(t=[(TRAIN/r.stage/r.cell/'COMPLETE.json').stat().st_mtime for r in done.itertuples()])
            display(last.sort_values('t').tail(5)[['stage','cell','learning_rate','best_epoch','validation_mae','elapsed_seconds']].round(3))
        if stop_when_idle and not running() and time.time()-started>30:
            print('Training process is not running. Finished, or stopped: see', LOG);break
        time.sleep(refresh)


def summary():
    """Validation MAE per stage/variant/horizon, mean over seeds (no test data)."""
    d=completed()
    if d.empty:return d
    keys=['stage','variant','family','lambda_max','horizon_hours']
    return d.groupby(keys).validation_mae.agg(['mean','std','count']).round(3)
