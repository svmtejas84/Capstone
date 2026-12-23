#!/usr/bin/env python3
"""Build the London model arrays (protocol v1) from the cleaned pipeline dataset.

Layout mirrors Bengaluru V3 `data_v3_causal_arrays.npz` so the same model code
applies. Pollutant input channels and the input mask are shifted one row
later, so the window ending at issue hour c only holds pollutant data from
hours <= c-1 (Bengaluru V3 causal rule). ERA5 weather and static channels are
valid-time aligned (retrospective weather, protocol decision 7).

Normalisation statistics use the training period only. Test-period targets
are copied into the array but nothing here reads or summarises them.
"""
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from pyproj import Transformer

ROOT=Path(__file__).resolve().parents[1]
PROTOCOL=os.environ.get('LONDON_PROTOCOL','v1')  # v3: docs/LONDON_PROTOCOL_V3.md
# v4 accepts provisional LAQN values too (pipeline/clean_rp.py)
CLEAN=ROOT/('data/processed/cleaned/london_pm25_rp' if PROTOCOL=='v4' else 'data/processed/cleaned/london_pm25')
NETWORK=ROOT/f'results/protocol_{PROTOCOL}/network.csv'
OUT=ROOT/f'data/processed/model/protocol_{PROTOCOL}'
PERIODS={'v1':{'train':('2021-01-01T00:00:00Z','2022-12-31T23:00:00Z'),
               'validation':('2023-01-01T00:00:00Z','2023-12-31T23:00:00Z'),
               'test':('2024-01-01T00:00:00Z','2024-12-31T23:00:00Z')},
         'v3':{'train':('2021-01-01T00:00:00Z','2023-12-31T23:00:00Z'),
               'validation':('2024-01-01T00:00:00Z','2024-12-31T23:00:00Z'),
               'test':('2025-01-01T00:00:00Z','2025-12-31T23:00:00Z')},
         # v4 (docs/PROTOCOL_V4.md): 2025 becomes validation; the untouched test is 2026 up to the last ERA5 month
         'v4':{'train':('2021-01-01T00:00:00Z','2024-12-31T23:00:00Z'),
               'validation':('2025-01-01T00:00:00Z','2025-12-31T23:00:00Z'),
               'test':('2026-01-01T00:00:00Z','2026-10-31T23:00:00Z')}}[PROTOCOL]
LAST_YEAR=int(PERIODS['test'][1][:4])
END=pd.Timestamp(PERIODS['test'][1]).tz_convert(None)  # last hour in the arrays
EMBARGO_HOURS=24
POLLUTANT_INPUTS=[('pm25','pm25_target','pm25_target_valid','pm25_target_age_h'),
                  ('pm10','PM10m_clean','PM10m_valid','PM10m_age_h'),
                  ('no2','NO2m_clean','NO2m_valid','NO2m_age_h')]
WEATHER=['cds_era5_u10_m_s','cds_era5_v10_m_s','cds_era5_temperature_2m_k','cds_era5_relative_humidity_pct',
         'cds_era5_surface_pressure_pa','cds_era5_precipitation_1h_mm']
AGE_CAP=168.0


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(stations):
    frames=[]
    for year in range(2021,LAST_YEAR+1):
        path=CLEAN/f'year={year}'/f'london_pm25_clean_{year}.parquet'
        cols=['source_station_id','utc_timestamp','latitude_wgs84','longitude_wgs84','surface_elevation_m_egm2008']
        cols+=[c for _,v,m,a in POLLUTANT_INPUTS for c in (v,m,a)]+WEATHER+['era5_available']
        frames.append(pq.read_table(path,columns=cols,filters=[('source_station_id','in',stations)]).to_pandas())
    return pd.concat(frames,ignore_index=True)


def grid(frame,column,times,stations,dtype=np.float32):
    pivot=frame.pivot(index='utc_timestamp',columns='source_station_id',values=column)
    return pivot.reindex(index=times,columns=stations).to_numpy(dtype=dtype)


def main():
    network=pd.read_csv(NETWORK);stations=sorted(network.site_code)
    frame=load(stations)
    times=pd.date_range('2021-01-01',END,freq='h',tz='UTC')
    frame=frame[frame.utc_timestamp<=times[-1]]
    if frame.duplicated(['source_station_id','utc_timestamp']).any():
        raise ValueError('duplicate station-hour')
    if len(frame)!=len(times)*len(stations):
        raise ValueError(f'expected {len(times)*len(stations)} rows, got {len(frame)}')
    if not frame.era5_available.all():
        raise ValueError(f'ERA5 incomplete for 2021-{LAST_YEAR}')
    train=np.asarray((times>=PERIODS['train'][0])&(times<=PERIODS['train'][1]))

    target=grid(frame,'pm25_target',times,stations)
    observed=grid(frame,'pm25_target_valid',times,stations,bool)
    target=np.where(observed,target,np.nan).astype(np.float32)

    channels,names,stats=[],[],{}
    for name,value,mask,age in POLLUTANT_INPUTS:
        v=grid(frame,value,times,stations);m=grid(frame,mask,times,stations,bool)
        a=grid(frame,age,times,stations)
        logv=np.where(m,np.log1p(np.clip(v,0,None)),np.nan)
        mu,sd=float(np.nanmean(logv[train])),float(np.nanstd(logv[train]))
        stats[name]={'log1p_mean':mu,'log1p_sd':sd}
        channels+=[np.where(m,(logv-mu)/sd,0.0),m.astype(np.float32),np.clip(a,0,AGE_CAP)/AGE_CAP]
        names+=[f'{name}_value_z',f'{name}_valid',f'{name}_age_frac']
    n_lagged=len(channels)
    for column in WEATHER:
        w=grid(frame,column,times,stations)
        mu,sd=float(w[train].mean()),float(w[train].std())
        stats[column]={'mean':mu,'sd':sd}
        channels.append((w-mu)/sd);names.append(column+'_z')
    elevation=frame.groupby('source_station_id').surface_elevation_m_egm2008.first().reindex(stations).to_numpy(np.float32)
    elev_z=(elevation-elevation.mean())/elevation.std()
    channels.append(np.broadcast_to(elev_z[None,:],(len(times),len(stations))));names.append('elevation_z')
    features=np.stack(channels,axis=-1).astype(np.float32)
    # Causal shift: pollutant inputs at row t come from hour t-1.
    features[1:,:,:n_lagged]=features[:-1,:,:n_lagged].copy();features[0,:,:n_lagged]=0.0
    input_observed=np.zeros_like(observed);input_observed[1:]=observed[:-1]

    with np.errstate(all='ignore'):
        station_mean=np.nanmean(target[train],axis=0)
    station_mean=np.where(np.isfinite(station_mean),station_mean,np.nanmean(target[train])).astype(np.float32)
    ffill=pd.DataFrame(target).ffill().to_numpy(np.float32)
    anchor=np.empty_like(target);anchor[0]=station_mean
    anchor[1:]=np.where(np.isfinite(ffill[:-1]),ffill[:-1],station_mean[None,:])

    meta=frame.groupby('source_station_id')[['latitude_wgs84','longitude_wgs84']].first().reindex(stations)
    x,y=Transformer.from_crs('EPSG:4326','EPSG:32630',always_xy=True).transform(meta.longitude_wgs84.values,meta.latitude_wgs84.values)
    u=grid(frame,'cds_era5_u10_m_s',times,stations);v=grid(frame,'cds_era5_v10_m_s',times,stations)

    assert np.isfinite(features).all() and np.isfinite(anchor).all()
    logy=np.log1p(np.clip(target[train][observed[train]],0,None))
    fit={'protocol':f'docs/LONDON_PROTOCOL_{PROTOCOL.upper()}.md','periods':PERIODS,'embargo_hours':EMBARGO_HOURS,
         'history_hours':12,'horizons':[1,3,6,12,24],'feature_names':names,'n_causally_lagged_channels':n_lagged,
         'target_log1p_mean':float(logy.mean()),'target_log1p_sd':float(logy.std()),
         'target_train_sd':float(np.clip(target[train][observed[train]],0,None).std()),
         'channel_stats_train_only':stats,'stations':stations,'crs':'EPSG:32630',
         **({'scored_stations':{k:sorted(network.site_code[network[f'scored_{k}']]) for k in ('validation','test')}}
            if 'scored_test' in network else {})}
    OUT.mkdir(parents=True,exist_ok=True)
    arrays=OUT/f'london_{PROTOCOL}_causal_arrays.npz'
    tmp=OUT/f'london_{PROTOCOL}_causal_arrays.tmp.npz'
    np.savez_compressed(tmp,times_ns=times.asi8,station_ids=np.array(stations),coordinates=np.column_stack([x,y]).astype(np.float32),
                        elevation_m=elevation,features=features,observed_target=target,observed_mask=observed,
                        input_observed_mask=input_observed,input_anchor=anchor,wind_u=u,wind_v=v,feature_names=np.array(names))
    tmp.replace(arrays)
    fit['arrays_sha256']=sha(arrays)
    (OUT/f'london_{PROTOCOL}_fit.json').write_text(json.dumps(fit,indent=2)+'\n')
    summary={'shape':list(features.shape),'stations':len(stations),'channels':names,
             'observed_targets_by_period':{k:int(observed[np.asarray((times>=a)&(times<=b))].sum()) for k,(a,b) in PERIODS.items()},
             'arrays':str(arrays.relative_to(ROOT)),'sha256':fit['arrays_sha256']}
    results=ROOT/f'results/protocol_{PROTOCOL}';results.mkdir(parents=True,exist_ok=True)
    (results/'arrays_summary.json').write_text(json.dumps({**summary,'fit':{k:v for k,v in fit.items() if k!='feature_names'}},indent=2)+'\n')
    print(json.dumps(summary,indent=1))


if __name__=='__main__':main()
