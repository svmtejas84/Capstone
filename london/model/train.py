#!/usr/bin/env python3
"""Restart-safe London protocol-v1 training (train/validation only; test is locked).

Stages, in order (each skips cells that already have COMPLETE.json):
  smoke     one batch per variant: shapes, finite loss and gradients
  lr        LR selection per horizon: original graph, no penalty, seed 11, 4 LRs (as Bengaluru V3)
  graph     RQ1: original / self_loops / rewired x 5 horizons x 5 seeds
  lag       RQ2: lag24 x 5 horizons x 5 seeds
  cross     RQ2 secondary: lag24_self_loops / lag24_rewired at 6 h x 5 seeds
  fairness  RQ3: 6 penalty families x 3 strengths at 6 h x 5 seeds
  all       lr, graph, lag, cross, fairness

Usage: python london/model/train.py --stage all
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from context import HORIZONS, RUNS, SEEDS, LondonContext  # noqa: E402
from src.stpignn.physics_v2 import batched_penalty  # noqa: E402

TRAIN=Path(__file__).resolve().parents[1]/'data/processed/model/protocol_v1/training'
LRS=[0.0001,0.0003,0.001,0.003]
FAMILIES=['actual_wind','within_month_shuffle','full_shuffle','reverse_wind','constant_north','laplacian']
STRENGTHS=[0.06,0.3,1.0]
LR_FILE=RUNS/'lr_selection.json'


def seed_all(seed):
    random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.benchmark=False


def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1<<22),b''):h.update(b)
    return h.hexdigest()


def atomic_json(path,obj):
    tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n');tmp.replace(path)


def save_atomic(path,payload):
    tmp=path.with_suffix('.tmp');torch.save(payload,tmp);tmp.replace(path)


def train_cell(ctx,out,lr,seed,family=None,strength=0.0):
    out.mkdir(parents=True,exist_ok=True);done=out/'COMPLETE.json'
    if done.exists():
        rec=json.loads(done.read_text())
        assert rec['array_sha256']==ctx.array_sha256 and sha(out/'best.pt')==rec['checkpoint_sha256']
        return rec
    seed_all(seed);model=ctx.make()
    opt=torch.optim.AdamW(model.parameters(),lr=lr,weight_decay=ctx.cfg['neural_weight_decay'])
    masks=ctx.mask_for(family) if family and family!='laplacian' else None
    best,best_epoch,best_state,stale,first,elapsed,hist=float('inf'),0,None,0,1,0.0,[]
    partial=out/'partial.pt'
    if partial.exists():
        s=torch.load(partial,map_location='cpu',weights_only=False)
        model.load_state_dict(s['model']);opt.load_state_dict(s['optimizer'])
        best,best_epoch,best_state,stale=s['best'],s['best_epoch'],s['best_state'],s['stale']
        first,elapsed,hist=s['epoch']+1,s['elapsed'],s['hist']
        torch.set_rng_state(s['torch_rng']);np.random.set_state(s['numpy_rng']);random.setstate(s['python_rng'])
        if torch.cuda.is_available():torch.cuda.set_rng_state_all(s['cuda_rng'])
    start=time.perf_counter()
    for epoch in range(first,ctx.cfg['neural_max_epochs']+1):
        model.train();sums=dict(data=0.,penalty=0.,active=0,batches=0)
        lam=strength*min(1.,epoch/5.)
        for index,x,y,valid,anchor,_ in ctx.batches('train',seed*1000+epoch):
            opt.zero_grad(set_to_none=True)
            z=ctx.forward(model,x,anchor)
            target=(torch.log1p(y.clamp_min(0))-ctx.mu)/ctx.sd
            data=((z-target).square()*valid).sum()/valid.sum().clamp_min(1)
            reg=z.new_zeros(());active=0
            if family:
                pm=torch.expm1(z*ctx.sd+ctx.mu)/ctx.physical_scale
                if family=='laplacian':
                    m=torch.ones((len(index),ctx.edge_index.shape[1]),device=ctx.device,dtype=torch.bool)
                    reg=batched_penalty(pm,ctx.edge_index,m,ctx.edge_distance,'laplacian')
                else:
                    m=torch.as_tensor(masks[index-ctx.horizon].copy(),device=ctx.device)
                    reg=batched_penalty(pm,ctx.edge_index,m,ctx.edge_distance,'corrected_mask')
                active=int(m.sum())
            loss=data+lam*reg
            if not bool(torch.isfinite(loss)):raise FloatingPointError((str(out),epoch))
            loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),.3);opt.step()
            sums['data']+=float(data.detach());sums['penalty']+=float(reg.detach());sums['active']+=active;sums['batches']+=1
        val=float(ctx.evaluate(model,'validation')['mae'])
        if epoch>=10:  # Bengaluru V3/V5 rule: select only after the penalty warm-up has settled
            if val<best:
                best,best_epoch,stale=val,epoch,0
                best_state={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
            else:stale+=1
        hist.append(dict(epoch=epoch,validation_mae=val,lambda_effective=lam,mean_data_loss=sums['data']/sums['batches'],
                         mean_penalty=sums['penalty']/sums['batches'],active_arcs=sums['active'],batches=sums['batches']))
        atomic_json(out/'epochs.json',hist)
        save_atomic(partial,dict(epoch=epoch,model=model.state_dict(),optimizer=opt.state_dict(),best=best,
            best_epoch=best_epoch,best_state=best_state,stale=stale,elapsed=elapsed+time.perf_counter()-start,hist=hist,
            torch_rng=torch.get_rng_state(),numpy_rng=np.random.get_state(),python_rng=random.getstate(),
            cuda_rng=torch.cuda.get_rng_state_all() if torch.cuda.is_available() else None))
        if stale>=ctx.cfg['neural_early_stopping_patience']:break
    assert best_state is not None
    ckpt=out/'best.pt'
    save_atomic(ckpt,dict(state_dict=best_state,variant=ctx.variant,family=family,strength=strength,horizon=ctx.horizon,
                          seed=seed,lr=lr,best_epoch=best_epoch,validation_mae=best,array_sha256=ctx.array_sha256))
    rec=dict(variant=ctx.variant,family=family or 'none',lambda_max=strength,horizon_hours=ctx.horizon,seed=seed,
             learning_rate=lr,best_epoch=best_epoch,epochs_run=epoch,validation_mae=best,
             elapsed_seconds=elapsed+time.perf_counter()-start,parameter_count=sum(p.numel() for p in model.parameters()),
             edge_count=int(ctx.edge_index.shape[1]),input_channels=int(ctx.features.shape[-1]),
             checkpoint_sha256=sha(ckpt),array_sha256=ctx.array_sha256)
    atomic_json(done,rec);partial.unlink(missing_ok=True)
    return rec


def selected_lr():
    if not LR_FILE.exists():raise FileNotFoundError('run --stage lr first')
    return {int(k):v for k,v in json.loads(LR_FILE.read_text())['selected'].items()}


def stage_smoke():
    for variant in ('original','self_loops','rewired','lag24','lag24_self_loops','lag24_rewired'):
        ctx=LondonContext(6,variant);seed_all(11)
        index,x,y,valid,anchor,_=next(ctx.batches('train'))
        model=ctx.make();z=ctx.forward(model,x,anchor)
        loss=((z-(torch.log1p(y.clamp_min(0))-ctx.mu)/ctx.sd).square()*valid).sum()/valid.sum()
        loss.backward()
        assert bool(torch.isfinite(loss)) and all(p.grad is None or bool(torch.isfinite(p.grad).all()) for p in model.parameters())
        print(json.dumps(dict(variant=variant,batch=list(x.shape),edges=int(ctx.edge_index.shape[1]),
              params=sum(p.numel() for p in model.parameters()),loss=float(loss),
              hours={k:len(v) for k,v in ctx.hours.items()},
              wind_arc_fraction=float(ctx.corrected_wind_mask[ctx.train_period].mean()),device=str(ctx.device))),flush=True)


def stage_lr():
    rows=[]
    for h in HORIZONS:
        ctx=LondonContext(h,'original')
        for lr in LRS:
            rows.append(train_cell(ctx,TRAIN/'lr'/f'h{h}_lr{lr:g}',lr,11));print(json.dumps(rows[-1]),flush=True)
    chosen={h:min((r for r in rows if r['horizon_hours']==h),key=lambda r:(r['validation_mae'],r['learning_rate']))['learning_rate']
            for h in HORIZONS}
    atomic_json(LR_FILE,dict(rule='seed 11, original graph, no penalty; lowest validation MAE (ties: lower LR)',
                             selected={str(k):v for k,v in chosen.items()},cells=rows))


def run_cells(stage,variants,horizons,families=((None,0.0),)):
    lrs=selected_lr();rows=[]
    for h in horizons:
        for variant in variants:
            ctx=LondonContext(h,variant)
            for family,strength in families:
                for seed in SEEDS:
                    name=f'h{h}_seed{seed}_{variant}'+(f'_{family}_lambda{strength:g}' if family else '')
                    rows.append(train_cell(ctx,TRAIN/stage/name,lrs[h],seed,family,strength))
                    print(json.dumps(rows[-1]),flush=True)
    atomic_json(RUNS/f'training_{stage}_summary.json',rows)


def main():
    p=argparse.ArgumentParser();p.add_argument('--stage',required=True,
        choices=['smoke','lr','graph','lag','cross','fairness','all']);a=p.parse_args()
    RUNS.mkdir(parents=True,exist_ok=True)
    if a.stage!='smoke':  # one campaign at a time: cells are shared on disk
        import fcntl
        TRAIN.mkdir(parents=True,exist_ok=True)
        lock=(TRAIN/'campaign.lock').open('w')
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:sys.exit('another London training campaign is already running')
    stages=['lr','graph','lag','cross','fairness'] if a.stage=='all' else [a.stage]
    for stage in stages:
        if stage=='smoke':stage_smoke()
        elif stage=='lr':stage_lr()
        elif stage=='graph':run_cells('graph',['original','self_loops','rewired'],HORIZONS)
        elif stage=='lag':run_cells('lag',['lag24'],HORIZONS)
        elif stage=='cross':run_cells('cross',['lag24_self_loops','lag24_rewired'],[6])
        elif stage=='fairness':
            run_cells('fairness',['original'],[6],[(f,s) for f in FAMILIES for s in STRENGTHS])
        (TRAIN/f'{stage}_COMPLETE').parent.mkdir(parents=True,exist_ok=True)
        (TRAIN/f'{stage}_COMPLETE').write_text('COMPLETE\n')


if __name__=='__main__':main()
