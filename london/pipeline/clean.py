"""Build the cleaned London station-hour dataset from the pipeline's raw pulls.

Raw files are never modified. Every rule comes from config.json['cleaning'],
and those rules are candidates pending supervisor review. Each published
value keeps its raw source next to it, so any rule can be undone downstream.

Per pollutant s:
  s_raw        value exactly as published (NaN if blank)
  s_qa         R / P as published
  s_negative   raw value < 0
  s_implausible raw value above cleaning.max_plausible_ug_m3
  s_valid      finite, accepted QA, plausible, and allowed by the negative policy
  s_clean      value where valid (0 for negatives under the 'zero' policy), else NaN
  s_age_h      hours since the last valid value, capped at cleaning.age_cap_hours
Target:
  pm25_target, pm25_target_valid, pm25_target_source ('PM25m', 'FINE/1.06' or ''),
  pm25_target_age_h
No splits, scaling, imputation of the target, or model-specific choices happen here.
"""
import csv
import hashlib
import json

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from common import CLEAN, IDENTITY, REPORT, ROOT, STATIC, WEATHER, load_state, log, now, save_state
from laqn import LABEL_TO_CODE

ERA5_COLUMNS=['cds_era5_u10_m_s','cds_era5_v10_m_s','cds_era5_temperature_2m_k','cds_era5_dewpoint_2m_k',
              'cds_era5_surface_pressure_pa','cds_era5_precipitation_1h_mm','cds_era5_wind_speed_m_s',
              'cds_era5_wind_from_degrees','cds_era5_relative_humidity_pct']


def latest_laqn(state,config):
    """Newest snapshot per station-year from the checkpoint."""
    files=[]
    for key,entry in sorted(state['laqn'].items()):
        site,year=key.split(':')
        if site in config['stations'] and int(year)>=config['start_year']:
            files.append((site,int(year),entry))
    return files


def read_laqn(files,species):
    frames=[]
    for site,year,entry in files:
        frame=pd.read_csv(ROOT/entry['file'],dtype=str,keep_default_na=False)
        frame['code']=frame['Species'].map(LABEL_TO_CODE)
        frame=frame[frame.code.isin(species)]
        frames.append(pd.DataFrame({
            'source_station_id':site,
            'utc_timestamp':pd.to_datetime(frame['ReadingDateTime'],format='%d/%m/%Y %H:%M',utc=True),
            'code':frame.code,'value':pd.to_numeric(frame['Value'].replace('',np.nan),errors='raise'),
            'qa':frame['Provisional or Ratified'].where(frame['Value']!='','')}))
    long=pd.concat(frames,ignore_index=True)
    if long.duplicated(['source_station_id','utc_timestamp','code']).any():
        raise ValueError('duplicate station/hour/species in LAQN pulls')
    return long


def read_weather(years):
    frames=[]
    for year in years:
        for month in range(1,13):
            path=WEATHER/f'year={year}'/f'month={month:02d}'/f'era5_station_hour_{year}{month:02d}.parquet'
            if path.exists():
                frames.append(pq.read_table(path,columns=['source_station_id','utc_timestamp']+ERA5_COLUMNS).to_pandas())
    if not frames:
        return pd.DataFrame(columns=['source_station_id','utc_timestamp']+ERA5_COLUMNS)
    return pd.concat(frames,ignore_index=True)


def station_static(stations):
    with IDENTITY.open(newline='') as handle:
        meta={r['source_site_code']:r for r in csv.DictReader(handle)}
    elevation=pq.read_table(STATIC,columns=['site_code','surface_elevation_m_egm2008']).to_pandas()
    elevation=dict(zip(elevation.site_code,elevation.surface_elevation_m_egm2008))
    return pd.DataFrame({'source_station_id':stations,
                         'latitude_wgs84':[float(meta[s]['latitude']) for s in stations],
                         'longitude_wgs84':[float(meta[s]['longitude']) for s in stations],
                         'site_type':[meta[s]['site_type'] for s in stations],
                         'surface_elevation_m_egm2008':[elevation.get(s,np.nan) for s in stations]})


def age_hours(frame,valid_column,cap):
    """Hours since the last valid value at the same station (cap if none yet)."""
    last=frame['utc_timestamp'].where(frame[valid_column]).groupby(frame['source_station_id']).ffill()
    age=(frame['utc_timestamp']-last).dt.total_seconds()/3600
    return age.fillna(cap).clip(upper=cap).astype('float32')


def add_consistency_flags(out,rules):
    """Flags only (values stay valid unless the config says mask): physically odd hours."""
    flags=rules.get('flags',{})
    if 'PM25m_valid' in out and 'PM10m_valid' in out:
        margin=flags.get('pm25_above_pm10_margin_ug_m3',5.0)
        out['PM25m_above_PM10m']=out.PM25m_valid&out.PM10m_valid&(out.PM25m_raw>out.PM10m_raw+margin)
    for code in [c for c in ('PM25m','PM10m','NO2m') if f'{c}_valid' in out]:
        valid=out[f'{code}_clean']
        median=valid.groupby(out.source_station_id).transform(
            lambda x:x.rolling(25,center=True,min_periods=12).median())
        spike=(valid>flags.get('spike_ratio',8.0)*median)&(valid>flags.get('spike_min_ug_m3',60.0))
        out[f'{code}_spike']=spike.fillna(False).astype(bool)
        if flags.get('mask_spikes',False):
            out.loc[out[f'{code}_spike'],f'{code}_valid']=False
            out.loc[out[f'{code}_spike'],f'{code}_clean']=float('nan')
            out[f'{code}_age_h']=age_hours(out,f'{code}_valid',rules['age_cap_hours'])


def build(config,state):
    rules=config['cleaning']
    species=config['species']
    files=latest_laqn(state,config)
    if not files:
        raise RuntimeError('no LAQN pulls in the checkpoint; run the update step first')
    long=read_laqn(files,species)
    def utc(text):
        stamp=pd.Timestamp(text)
        return stamp.tz_localize('UTC') if stamp.tzinfo is None else stamp.tz_convert('UTC')
    end=max(utc(e['end_exclusive']) for _,_,e in files)
    hours=pd.date_range(utc(f"{config['start_year']}-01-01"),end,freq='h',inclusive='left')
    grid=pd.MultiIndex.from_product([config['stations'],hours],names=['source_station_id','utc_timestamp'])
    out=pd.DataFrame(index=grid).reset_index()
    for code in species:
        part=long[long.code==code].set_index(['source_station_id','utc_timestamp'])
        part=part.reindex(grid)
        raw=part['value'].to_numpy(dtype='float64')
        qa=part['qa'].fillna('').to_numpy()
        finite=np.isfinite(raw)
        negative=finite&(raw<0)
        implausible=finite&(raw>rules['max_plausible_ug_m3'])
        valid=finite&np.isin(qa,rules['accepted_qa'])&~implausible
        if rules['negative_policy']=='mask':
            valid&=~negative
        clean=np.where(valid,raw,np.nan)
        if rules['negative_policy']=='zero':
            clean=np.where(valid&negative,0.0,clean)
        out[f'{code}_raw']=raw;out[f'{code}_qa']=qa
        out[f'{code}_negative']=negative;out[f'{code}_implausible']=implausible
        out[f'{code}_valid']=valid;out[f'{code}_clean']=clean
        out[f'{code}_age_h']=age_hours(out,f'{code}_valid',rules['age_cap_hours'])
    add_consistency_flags(out,rules)
    target=rules['target_species']
    out['pm25_target']=out[f'{target}_clean']
    out['pm25_target_valid']=out[f'{target}_valid']
    out['pm25_target_source']=np.where(out[f'{target}_valid'],target,'')
    fill=rules['fidas_fine_fill']
    if fill['enabled'] and 'FINE' in species:
        use=(~out['pm25_target_valid'])&out['FINE_valid']&out.source_station_id.isin(fill['stations'])
        out.loc[use,'pm25_target']=out.loc[use,'FINE_clean']/fill['divisor']
        out.loc[use,'pm25_target_valid']=True
        out.loc[use,'pm25_target_source']=f"FINE/{fill['divisor']}"
    out['pm25_target_age_h']=age_hours(out,'pm25_target_valid',rules['age_cap_hours'])
    weather=read_weather(sorted(set(hours.year)))
    out=out.merge(weather,on=['source_station_id','utc_timestamp'],how='left',validate='one_to_one')
    out['era5_available']=out['cds_era5_u10_m_s'].notna()
    out=out.merge(station_static(config['stations']),on='source_station_id',how='left',validate='many_to_one')
    return out,files


def fingerprint(config,files,years):
    parts=[config['_sha256']]+[e['sha256'] for _,_,e in files]
    for year in years:
        for month in range(1,13):
            p=WEATHER/f'year={year}'/f'month={month:02d}'/f'era5_station_hour_{year}{month:02d}.parquet'
            if p.exists():parts.append(f'{p.name}:{p.stat().st_size}')
    return hashlib.sha256('|'.join(parts).encode()).hexdigest()


def run(config,force=False):
    state=load_state()
    files=latest_laqn(state,config)
    years=sorted({y for _,y,_ in files})
    key=fingerprint(config,files,years)
    if not force and state['clean'].get('fingerprint')==key:
        return {'skipped':'inputs unchanged since last clean','years':years}
    out,files=build(config,state)
    CLEAN.mkdir(parents=True,exist_ok=True);REPORT.mkdir(parents=True,exist_ok=True)
    report=[]
    for year,frame in out.groupby(out.utc_timestamp.dt.year):
        target=CLEAN/f'year={year}'/f'london_pm25_clean_{year}.parquet'
        target.parent.mkdir(parents=True,exist_ok=True)
        tmp=target.with_name(target.name+'.part')
        pq.write_table(pa.Table.from_pandas(frame,preserve_index=False),tmp,compression='zstd')
        tmp.replace(target)
        row={'year':int(year),'station_hours':len(frame),'last_hour_utc':str(frame.utc_timestamp.max()),
             'pm25_target_valid':int(frame.pm25_target_valid.sum()),
             'pm25_from_fine':int(((frame.pm25_target_source!=config['cleaning']['target_species'])
                                   &frame.pm25_target_valid).sum()),
             'era5_available':int(frame.era5_available.sum())}
        for code in config['species']:
            row[f'{code}_valid']=int(frame[f'{code}_valid'].sum())
            row[f'{code}_provisional']=int((frame[f'{code}_qa']=='P').sum())
            row[f'{code}_negative']=int(frame[f'{code}_negative'].sum())
            row[f'{code}_implausible']=int(frame[f'{code}_implausible'].sum())
            if f'{code}_spike' in frame:row[f'{code}_spike']=int(frame[f'{code}_spike'].sum())
        if 'PM25m_above_PM10m' in frame:row['PM25m_above_PM10m']=int(frame['PM25m_above_PM10m'].sum())
        report.append(row)
    with (REPORT/'cleaning_report.csv').open('w',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(report[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(report)
    manifest={'dataset':'London PM2.5 cleaned station-hour (pipeline)','status':'CANDIDATE_RULES; NO_SPLITS; NOT_SCALED',
              'built_utc':now().isoformat(),'config_sha256':config['_sha256'],'cleaning':config['cleaning'],
              'stations':config['stations'],'species':config['species'],'input_fingerprint':key,
              'laqn_inputs':[{'station':s,'year':y,'file':e['file'],'sha256':e['sha256']} for s,y,e in files],
              'years':report}
    (CLEAN/'manifest.json').write_text(json.dumps(manifest,indent=1,default=str)+'\n')
    state['clean']={'fingerprint':key,'built_utc':manifest['built_utc'],'years':[r['year'] for r in report]}
    save_state(state)
    log('clean_built',years=[r['year'] for r in report])
    return {'years':[r['year'] for r in report],'report':str((REPORT/'cleaning_report.csv').relative_to(ROOT))}
