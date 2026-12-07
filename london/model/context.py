"""London protocol-v1 training context, interface-compatible with Bengaluru V3/V5.

Reuses the Bengaluru model (`stpignn_corrected` GINEConv-GRU), graph builder and
penalty unchanged. Differences from Bengaluru, all set by
docs/LONDON_PROTOCOL_V1.md: London arrays and fit file, 21 stations, per-station
ERA5 wind for arc masks (Bengaluru had one wind series), 24 h embargo before
validation and test, and a test guard (test scoring needs the committed
validation selection).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

LONDON=Path(__file__).resolve().parents[1]
BANGALORE=LONDON.parent/'bangalore'
sys.path.insert(0,str(BANGALORE))
from src.stpignn.evaluation import evaluate_arrays  # noqa: E402
from src.stpignn.models_v2 import make_model  # noqa: E402
from src.stpignn.station_graph import directed_knn_graph  # noqa: E402

# Protocol version: v1 (default; 21 stations, test 2024) or v3 (all stations, test 2025).
# Set LONDON_PROTOCOL=v3 in the environment to point every script at the v3 data.
PROTOCOL=os.environ.get('LONDON_PROTOCOL','v1')
DATA=LONDON/f'data/processed/model/protocol_{PROTOCOL}'
# Weather sensitivity (v3 only): LONDON_WEATHER=ifs_stitched|ifs_day1 swaps the 2024-25 ERA5 inputs for
# archived IFS forecasts (model/forecast_weather.py). Only test scoring of frozen models uses it, and every
# test output path gets the weather name appended (tag()), so the ERA5 results are never overwritten.
WEATHER=os.environ.get('LONDON_WEATHER','')
ARR=DATA/(f'london_{PROTOCOL}_causal_arrays_{WEATHER}.npz' if WEATHER else f'london_{PROTOCOL}_causal_arrays.npz')
FIT=DATA/f'london_{PROTOCOL}_fit.json'
RUNS=LONDON/f'results/protocol_{PROTOCOL}'
SELECTION=RUNS/'VALIDATION_SELECTION.json'
CONE=np.deg2rad(37.5)
SEEDS=[11,23,37,51,79]          # Bengaluru V3/V5 seeds


def tag(split):
    """Name used in output paths: 'test' becomes 'test_<weather>' under a weather sensitivity run."""
    if WEATHER and split!='test':
        raise ValueError('LONDON_WEATHER is only for rescoring the test year with frozen models')
    return f'{split}_{WEATHER}' if WEATHER else split


HORIZONS=[1,3,6,12,24]
CFG=dict(neural_batch_size=512,station_graph_neighbours=4,neural_hidden_dim=64,
         neural_weight_decay=.01,neural_max_epochs=30,neural_early_stopping_patience=5)


def rewire_preserving_degree(edge_index,n,seed=2026):
    """Bengaluru V5 directed destination swaps; preserves every in/out degree."""
    rng=np.random.default_rng(seed)
    e=np.array(edge_index,copy=True);pairs=set(map(tuple,e.T));accepted=0
    for _ in range(4000):
        i,j=rng.choice(e.shape[1],2,replace=False)
        a,b=map(int,e[:,i]);c,d=map(int,e[:,j])
        if len({a,b,c,d})<4 or (a,d) in pairs or (c,b) in pairs:continue
        pairs.remove((a,b));pairs.remove((c,d));pairs.add((a,d));pairs.add((c,b))
        e[1,i],e[1,j]=d,b;accepted+=1
    assert accepted>0 and len(pairs)==e.shape[1]
    assert np.array_equal(np.bincount(e[0],minlength=n),np.bincount(edge_index[0],minlength=n))
    assert np.array_equal(np.bincount(e[1],minlength=n),np.bincount(edge_index[1],minlength=n))
    return e


class LondonContext:
    def __init__(self,horizon,variant='original',device=None,history=None):
        self.cfg=CFG;self.horizon=horizon;self.variant=variant
        z=np.load(ARR);fit=json.loads(FIT.read_text())
        self.fit=fit;self.array_sha256=fit['arrays_sha256']
        self.mu=float(fit['target_log1p_mean']);self.sd=float(fit['target_log1p_sd'])
        self.physical_scale=float(fit['target_train_sd'])
        self.times=pd.DatetimeIndex(pd.to_datetime(z['times_ns'],utc=True))
        self.y=z['observed_target'];self.observed=z['observed_mask']
        self.input_observed=z['input_observed_mask'];self.anchor=z['input_anchor']
        self.station_ids=z['station_ids'];self.xy=z['coordinates'].astype(np.float64);self.n=len(self.station_ids)
        self.history=int(history or fit['history_hours'])  # protocol v2 attention uses 24/48 h
        self.device=device or torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        hour=self.times.hour.to_numpy();dow=self.times.dayofweek.to_numpy()
        calendar=np.stack((np.sin(2*np.pi*hour/24),np.cos(2*np.pi*hour/24),
                           np.sin(2*np.pi*dow/7),np.cos(2*np.pi*dow/7)),-1).astype(np.float32)
        base=z['features']
        self.base_channels=base.shape[-1]+1+4
        parts=[base,(~self.input_observed)[...,None].astype(np.float32),
               np.broadcast_to(calendar[:,None,:],(len(self.times),self.n,4))]
        if variant.startswith('lag24'):
            parts.append(np.zeros((len(self.times),self.n,3),np.float32))
            obs=self.observed
            self.latest_observed=np.maximum.accumulate(np.where(obs,np.arange(len(obs))[:,None],-1),axis=0)
        self.features=np.ascontiguousarray(np.concatenate(parts,-1),dtype=np.float32)
        edge,_=directed_knn_graph(self.xy,CFG['station_graph_neighbours'])
        edge=edge.numpy()
        if variant.endswith('self_loops'):
            edge=np.stack((np.arange(self.n),np.arange(self.n)))
        elif variant.endswith('rewired'):
            edge=rewire_preserving_degree(edge,self.n)
        self._set_edges(edge)
        self._wind(z['wind_u'],z['wind_v'])
        self.train_period=self._period('train')
        # v3: only stations meeting the coverage rule for a period are scored there (all are inputs)
        scored=fit.get('scored_stations',{})
        self.scored={k:np.isin(self.station_ids,scored[k]) if k in scored else np.ones(self.n,bool)
                     for k in ('train','validation','test')}
        self.hours={}
        for name in ('train','validation','test'):
            period=self._period(name)
            if name!='train':  # 24 h embargo: first targets of a later period are skipped
                start=np.flatnonzero(period)[0];period[start:start+int(fit['embargo_hours'])]=False
            period[:self.history-1+horizon]=False
            eligible=self.observed&period[:,None]&self.scored[name][None,:]
            if name!='test':
                idx=np.maximum(np.arange(len(self.times))-horizon,0)
                eligible&=self.input_observed[idx]
            self.hours[name]=np.flatnonzero(eligible.any(1))

    def _period(self,name):
        a,b=self.fit['periods'][name]
        return np.asarray((self.times>=pd.Timestamp(a))&(self.times<=pd.Timestamp(b)))

    def _set_edges(self,e):
        e=np.asarray(e,np.int64)
        length=np.linalg.norm(self.xy[e[1]]-self.xy[e[0]],axis=1).astype(np.float32)
        self.edge_np=e;self.edge_length=length
        self.edge_index=torch.as_tensor(e,device=self.device)
        self.edge_distance=torch.as_tensor(length[:,None],device=self.device)
        self.edge_attr=torch.log1p(self.edge_distance)

    def _wind(self,u,v):
        """Arc masks from the wind at each arc's source station (towards-direction)."""
        src,dst=self.edge_np
        delta=self.xy[dst]-self.xy[src]
        self.bearing=np.arctan2(delta[:,0],delta[:,1])
        speed=np.hypot(u,v)
        towards=np.where(speed>0,np.arctan2(u,v),np.nan)  # radians clockwise from north
        self.wind_towards=towards
        arc=towards[:,src]
        angle=np.abs(np.angle(np.exp(1j*(arc-self.bearing[None,:]))))
        self.corrected_wind_mask=np.isfinite(arc)&(angle<=CONE)
        self.corrected_wind_mask[:,np.linalg.norm(delta,axis=1)==0]=False  # self loops carry no transport
        self.wind_along=np.nan_to_num(speed[:,src]*np.cos(arc-self.bearing[None,:]),nan=0).astype(np.float32)

    def mask_for(self,family):
        """Penalty arc masks for the V5 fairness families (same seeds as Bengaluru)."""
        base=self.corrected_wind_mask
        if family=='actual_wind':return base
        if family=='within_month_shuffle':
            out=base.copy();rng=np.random.default_rng(4303)
            month=self.times.year.to_numpy()*12+self.times.month.to_numpy()
            for key in np.unique(month):
                idx=np.flatnonzero(month==key);out[idx]=base[rng.permutation(idx)]
            return out
        if family=='full_shuffle':
            out=base.copy();rng=np.random.default_rng(4404)
            idx=np.flatnonzero(self.train_period);out[idx]=base[rng.permutation(idx)]
            return out
        if family in ('reverse_wind','constant_north'):
            src=self.edge_np[0]
            to=self.wind_towards[:,src]
            to=(to+np.pi) if family=='reverse_wind' else np.where(np.isfinite(to),0.0,np.nan)
            angle=np.abs(np.angle(np.exp(1j*(to-self.bearing[None,:]))))
            return np.isfinite(to)&(angle<=CONE)
        raise ValueError(family)

    def batches(self,name,shuffle_seed=None):
        if name=='test' and not SELECTION.exists():
            raise PermissionError(f'test is locked until results/protocol_{PROTOCOL}/VALIDATION_SELECTION.json is committed')
        hours=self.hours[name].copy()
        if shuffle_seed is not None:np.random.default_rng(shuffle_seed).shuffle(hours)
        bs=int(self.cfg['neural_batch_size'])
        for start in range(0,len(hours),bs):
            index=hours[start:start+bs];cutoff=index-self.horizon
            window=cutoff[:,None]-np.arange(self.history-1,-1,-1)[None,:]
            assert (window>=0).all() and (window<=cutoff[:,None]).all()
            x=self.features[window].copy()
            if self.variant.startswith('lag24'):
                k=self.base_channels
                daily=index-24;ok=(daily>=0)&(daily<cutoff);safe=np.maximum(daily,0)
                genuine=ok[:,None]&self.observed[safe]
                fallback=np.where(daily[:,None]>0,self.latest_observed[np.maximum(daily-1,0)],-1)
                source=np.where(genuine,daily[:,None],fallback)
                age=np.where(source>=0,cutoff[:,None]-source,168)
                value=np.maximum(0,np.where(genuine,np.nan_to_num(self.y[safe],nan=0),self.anchor[safe]))
                x[:,-1,:,k]=(np.log1p(value)-self.mu)/self.sd
                x[:,-1,:,k+1]=genuine.astype(np.float32)
                x[:,-1,:,k+2]=np.minimum(age,168)/168
                assert np.all(source<cutoff[:,None])
            y=torch.as_tensor(np.nan_to_num(self.y[index],nan=0).copy(),device=self.device)
            valid=self.observed[index]&self.scored[name][None,:]
            if name!='test':valid&=self.input_observed[cutoff]
            yield (index,torch.as_tensor(x,device=self.device),y,torch.as_tensor(valid,device=self.device),
                   torch.as_tensor(self.anchor[cutoff].copy(),device=self.device),
                   torch.as_tensor(self.wind_along[cutoff].copy(),device=self.device))

    def make(self):
        return make_model('stpignn_corrected',self.features.shape[-1],int(self.cfg['neural_hidden_dim']),1).to(self.device)

    def forward(self,model,x,anchor):
        anchor_z=(torch.log1p(anchor.clamp_min(0))-self.mu)/self.sd
        return model(x,self.edge_index,self.edge_distance)+anchor_z

    def evaluate(self,model,split,collect=False):
        model.eval();preds,truths,ti,sj=[],[],[],[]
        with torch.no_grad():
            for index,x,y,mask,anchor,_ in self.batches(split):
                pred=torch.expm1(self.forward(model,x,anchor)*self.sd+self.mu)
                rows,cols=np.where(mask.cpu().numpy())
                preds.append(pred.cpu().numpy()[rows,cols]);truths.append(y.cpu().numpy()[rows,cols])
                if collect:ti.append(index[rows]);sj.append(cols)
        p,t=np.concatenate(preds),np.concatenate(truths)
        result=evaluate_arrays(p,t,np.ones(len(t),bool))
        if collect:result.update(pred=p,truth=t,time_index=np.concatenate(ti),station_index=np.concatenate(sj))
        return result
