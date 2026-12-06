#!/usr/bin/env python3
"""Simple temporal baselines for London protocol v1, on the same scored pairs as the neural model.

Methods (Bengaluru V5 set): persistence (last observed value before issue),
same_hour_yesterday (V5 strict-prior rule with causal fallback), climatology
(station x hour-of-day x day-of-week median, train only), station_train_mean,
ridge (log target on issue-row features, train only).

`--split validation` runs now. `--split test` needs the committed validation
selection, like every other test read.
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.linear_model import Ridge

sys.path.insert(0,str(Path(__file__).resolve().parent))
from context import HORIZONS, RUNS, SELECTION, LondonContext  # noqa: E402
from src.stpignn.evaluation import evaluate_arrays  # noqa: E402

OUT=Path(__file__).resolve().parents[1]/'data/processed/model/protocol_v1/baselines'


def scored_pairs(ctx,split):
    """Exactly the (hour, station) pairs the neural evaluation scores."""
    rows,cols=[],[]
    for index,_,_,mask,_,_ in ctx.batches(split):
        r,c=np.where(mask.cpu().numpy());rows.append(index[r]);cols.append(c)
    return np.concatenate(rows),np.concatenate(cols)


def predictions(ctx,t,s):
    h=ctx.horizon;cutoff=t-h;y=ctx.y;obs=ctx.observed
    out={'persistence':ctx.anchor[cutoff,s]}
    daily=t-24;ok=(daily>=0)&(daily<cutoff);safe=np.maximum(daily,0)
    genuine=ok&obs[safe,s]
    latest=np.maximum.accumulate(np.where(obs,np.arange(len(obs))[:,None],-1),axis=0)
    fallback=np.where(daily>0,latest[np.maximum(daily-1,0),s],-1)
    value=np.where(genuine,np.nan_to_num(y[safe,s]),np.where(fallback>=0,np.nan_to_num(y[np.maximum(fallback,0),s]),ctx.anchor[cutoff,s]))
    out['same_hour_yesterday']=value
    train=ctx.train_period
    key=ctx.times.hour.to_numpy()*7+ctx.times.dayofweek.to_numpy()
    clim=np.full((168,ctx.n),np.nan,np.float32)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',RuntimeWarning)
        for k in range(168):clim[k]=np.nanmedian(y[train&(key==k)],axis=0)
        mean=np.nanmean(y[train],axis=0)
    out['climatology']=np.where(np.isfinite(clim[key[t],s]),clim[key[t],s],mean[s])
    out['station_train_mean']=mean[s]
    # Ridge: issue-row features (already causal) -> log target, fitted on train pairs only.
    ti,si=scored_pairs(ctx,'train')
    x_tr=ctx.features[ti-h,si];target=(np.log1p(np.clip(y[ti,si],0,None))-ctx.mu)/ctx.sd
    anchor_z=lambda a:(np.log1p(np.clip(a,0,None))-ctx.mu)/ctx.sd
    ridge=Ridge(alpha=1.0).fit(np.column_stack([x_tr,anchor_z(ctx.anchor[ti-h,si])]),target)
    z=ridge.predict(np.column_stack([ctx.features[cutoff,s],anchor_z(ctx.anchor[cutoff,s])]))
    out['ridge']=np.expm1(z*ctx.sd+ctx.mu)
    return out


def main():
    p=argparse.ArgumentParser();p.add_argument('--split',choices=['validation','test'],default='validation');a=p.parse_args()
    if a.split=='test' and not SELECTION.exists():
        sys.exit('test is locked until results/protocol_v1/VALIDATION_SELECTION.json is committed')
    OUT.mkdir(parents=True,exist_ok=True);rows=[]
    for h in HORIZONS:
        ctx=LondonContext(h,'original',device='cpu')
        t,s=scored_pairs(ctx,a.split);truth=ctx.y[t,s]
        preds=predictions(ctx,t,s)
        np.savez_compressed(OUT/f'{a.split}_h{h}.npz',time_index=t,station_index=s,truth=truth,**preds)
        for name,pred in preds.items():
            r=evaluate_arrays(pred,truth,np.ones(len(truth),bool))
            rows.append(dict(split=a.split,horizon_hours=h,method=name,n=r['n'],mae=r['mae'],rmse=r['rmse'],bias=r['bias']))
            print(json.dumps(rows[-1]),flush=True)
    (RUNS/f'baselines_{a.split}.json').write_text(json.dumps(rows,indent=2)+'\n')


if __name__=='__main__':main()
