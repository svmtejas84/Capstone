#!/usr/bin/env python3
"""CPU-only build check for a candidate London station graph and input tensor.

This is plumbing verification, not protocol freezing. It uses the provisional
25-code Tier A+B R-only network and the 2021 D4 integrated view. It does not
create train/validation/test partitions, fit scalers or models, rank stations
by concentration, or report concentration statistics. Only integrity counts
(shapes, masks, finiteness, connectivity) are written.
"""
import argparse
import csv
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import torch
from pyproj import Transformer

ROOT=Path(__file__).resolve().parents[1]

def _bengaluru_graph_builder():
    # Load the Bengaluru module file directly; the package __init__ pulls in
    # unrelated training code. Reusing it keeps the graph rule identical.
    import importlib.util
    spec=importlib.util.spec_from_file_location('bengaluru_station_graph',
                                                ROOT.parent/'bangalore/src/stpignn/station_graph.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.directed_knn_graph


directed_knn_graph=_bengaluru_graph_builder()

INTEGRATED=ROOT/'data/processed/integrated/retrospective_station_hour_d4'
OUT=ROOT/'results/dryrun_graph_tensor'
# Candidate channels only; the frozen registry is a supervisor decision.
POLLUTANTS=('PM25m','PM10m','NO2m')
ERA5=('cds_era5_u10_m_s','cds_era5_v10_m_s','cds_era5_temperature_2m_k','cds_era5_relative_humidity_pct',
      'cds_era5_surface_pressure_pa','cds_era5_precipitation_1h_mm')
STATIC=('surface_elevation_m_egm2008',)
WINDOW=12        # Bengaluru corrected backbone input length (hours)
NEIGHBOURS=4     # Bengaluru corrected directed k-NN
HALF_ANGLE=37.5  # Bengaluru wind-cone half-angle (degrees)


def primary_codes():
    with (ROOT/'results/gate_l0c/station_eligibility_l0c.csv').open(newline='') as f:
        codes=sorted(r['site_code'] for r in csv.DictReader(f) if r['tier_A_plus_B_ratified_coverage_pass']=='YES')
    if len(codes)!=25:
        raise ValueError(f'historical L0C network changed: {len(codes)}')
    return codes


def load_year(year,codes):
    path=INTEGRATED/f'year={year}'/f'london_retrospective_d4_{year}.parquet'
    columns=(['source_station_id','utc_timestamp','latitude_wgs84','longitude_wgs84','site_type']+
             [f'{p}_{s}' for p in POLLUTANTS for s in ('value','observed','qa')]+list(ERA5)+['cds_era5_available']+list(STATIC))
    frame=pq.read_table(path,columns=columns).to_pandas()
    frame=frame[frame.source_station_id.isin(codes)]
    return frame,path


def graph_checks(stations):
    to_utm=Transformer.from_crs('EPSG:4326','EPSG:32630',always_xy=True)
    x,y=to_utm.transform(stations.longitude_wgs84.to_numpy(),stations.latitude_wgs84.to_numpy())
    xy=np.column_stack([x,y])
    edge_index,length=directed_knn_graph(xy,NEIGHBOURS)
    src,dst=edge_index.numpy()
    length=length.numpy().ravel()
    # Bearing from source to destination, degrees clockwise from grid north.
    dx,dy=xy[dst,0]-xy[src,0],xy[dst,1]-xy[src,1]
    bearing=np.degrees(np.arctan2(dx,dy))%360
    n=len(xy)
    reach=np.eye(n,dtype=bool)
    adjacency=np.zeros((n,n),dtype=bool);adjacency[src,dst]=True
    undirected=adjacency|adjacency.T
    for _ in range(n):  # transitive closure, n is tiny
        reach=reach|((reach.astype(int)@undirected.astype(int))>0)
    weak_components=len({tuple(row) for row in reach})
    strong=np.eye(n,dtype=bool)
    for _ in range(n):
        strong=strong|((strong.astype(int)@adjacency.astype(int))>0)
    strongly_connected=bool((strong&strong.T).all())
    in_degree=np.bincount(dst,minlength=n)
    reciprocal=int((adjacency&adjacency.T).sum()//2)
    return {
        'nodes':int(n),'edges':int(len(src)),'neighbours':NEIGHBOURS,'crs':'EPSG:32630 (UTM 30N)',
        'duplicate_coordinates':int(n-len({(round(a,3),round(b,3)) for a,b in xy})),
        'zero_length_edges':int((length<1.0).sum()),
        'edge_length_m':{'min':float(length.min()),'median':float(np.median(length)),'max':float(length.max())},
        'bearing_finite':bool(np.isfinite(bearing).all()),
        'weakly_connected_components':int(weak_components),
        'strongly_connected':strongly_connected,
        'in_degree':{'min':int(in_degree.min()),'max':int(in_degree.max()),
                     'zero_in_degree_nodes':[stations.source_station_id.iloc[i] for i in np.where(in_degree==0)[0]]},
        'reciprocal_edge_pairs':reciprocal,
        'wind_cone_half_angle_deg':HALF_ANGLE,
    }


def tensor_checks(frame,codes,year):
    hours=np.array(sorted(frame.utc_timestamp.unique()))
    expected=(datetime(year+1,1,1,tzinfo=timezone.utc)-datetime(year,1,1,tzinfo=timezone.utc)).days*24
    frame=frame.set_index(['utc_timestamp','source_station_id']).sort_index()
    if frame.index.duplicated().any():
        raise ValueError('duplicate station-hour key')
    full=frame.reindex(pd_index(hours,codes))
    T,N=len(hours),len(codes)
    def grid(column,dtype=np.float32):
        return full[column].to_numpy(dtype=dtype,na_value=np.nan if dtype!=bool else False).reshape(T,N)
    channels,names,report={},[],{}
    for p in POLLUTANTS:
        value=grid(f'{p}_value')
        observed=grid(f'{p}_observed',bool)
        ratified=(full[f'{p}_qa'].to_numpy()=='R').reshape(T,N)
        target_mask=observed&ratified&np.isfinite(value)
        age=np.zeros((T,N),dtype=np.float32);last=np.full(N,-1)
        for t in range(T):
            last=np.where(target_mask[t],t,last)
            age[t]=np.where(last>=0,t-last,np.nan)
        report[p]={'observed_fraction':float(observed.mean()),'ratified_fraction':float(target_mask.mean()),
                   'observed_but_nonfinite':int((observed&~np.isfinite(value)).sum()),
                   'unobserved_but_finite':int((~observed&np.isfinite(value)).sum()),
                   'negative_ratified_hours':int((target_mask&(value<0)).sum()),
                   'stations_never_ratified':[codes[i] for i in np.where(~target_mask.any(0))[0]],
                   'max_age_h':float(np.nanmax(age)) if np.isfinite(age).any() else None}
        channels[f'{p}_value']=np.where(target_mask,value,0.0).astype(np.float32)
        channels[f'{p}_mask']=target_mask.astype(np.float32)
        channels[f'{p}_age_h']=np.nan_to_num(age,nan=float(T)).astype(np.float32)
    available=grid('cds_era5_available',bool)
    for c in ERA5:
        value=grid(c)
        report[c]={'nonfinite_where_available':int((available&~np.isfinite(value)).sum()),
                   'available_fraction':float(available.mean())}
        channels[c]=np.nan_to_num(value,nan=0.0)
    for c in STATIC:
        value=grid(c)
        varies=int((np.nanmax(value,0)-np.nanmin(value,0)>1e-6).sum())
        report[c]={'nonfinite':int((~np.isfinite(value)).sum()),'stations_varying_over_time':varies}
        channels[c]=np.nan_to_num(value,nan=0.0)
    names=list(channels)
    x=torch.from_numpy(np.stack([channels[n] for n in names],axis=-1))  # [T,N,C]
    target=channels['PM25m_mask']
    # Windows: WINDOW input hours, next-hour PM2.5 target observed at >=1 station.
    usable=sum(bool(target[t+WINDOW].any()) for t in range(T-WINDOW))
    covered_targets=int(sum(target[t+WINDOW].sum() for t in range(T-WINDOW)))
    return {
        'hours':int(T),'expected_hours':int(expected),'hour_grid_complete':bool(T==expected),
        'rows_after_reindex':int(len(full)),'missing_station_hours':int(full['latitude_wgs84'].isna().sum()),
        'tensor_shape':list(x.shape),'tensor_dtype':str(x.dtype),'tensor_mib':round(x.numel()*4/2**20,2),
        'tensor_all_finite':bool(torch.isfinite(x).all()),'channels':names,
        'input_window_h':WINDOW,'windows_with_any_target':int(usable),'window_total':int(T-WINDOW),
        'next_hour_target_station_hours':covered_targets,'channel_checks':report,
    }


def pd_index(hours,codes):
    import pandas as pd
    return pd.MultiIndex.from_product([hours,codes],names=['utc_timestamp','source_station_id'])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--year',type=int,default=2021)
    args=parser.parse_args()
    codes=primary_codes()
    frame,path=load_year(args.year,codes)
    stations=(frame.groupby('source_station_id')[['latitude_wgs84','longitude_wgs84','site_type']]
              .agg(lambda s:s.dropna().unique().tolist()))
    if any(len(v)!=1 for col in stations for v in stations[col]):
        raise ValueError('station coordinates or site type vary within the year')
    stations=stations.apply(lambda col:col.str[0]).reindex(codes).reset_index()
    if stations.isna().any().any():
        raise ValueError('a primary code is missing from the integrated view')
    result={'status':'DRY_RUN_ONLY; NOT_PROTOCOL; NO_SPLITS; NO_MODEL',
            'created_utc':datetime.now(timezone.utc).isoformat(),
            'source':str(path.relative_to(ROOT)),'year':args.year,'stations':codes,
            'site_types':stations.site_type.value_counts().to_dict(),
            'graph':graph_checks(stations),'tensor':tensor_checks(frame,codes,args.year)}
    OUT.mkdir(parents=True,exist_ok=True)
    target=OUT/f'dryrun_{args.year}.json'
    target.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:result[k] for k in ('graph',)},indent=1))
    t=result['tensor']
    print({k:t[k] for k in t if k!='channel_checks'})
    print(json.dumps(t['channel_checks'],indent=1))
    print('WROTE',target.relative_to(ROOT))


if __name__=='__main__':main()
