"""Offline tests for the one-command London update pipeline (no network)."""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
import common
import laqn
import era5
import clean

HEADER='Site,Species,ReadingDateTime,Value,Units,Provisional or Ratified\r\n'


def csv_bytes(rows):
    return (HEADER+''.join(','.join(r)+'\r\n' for r in rows)).encode()


def test_laqn_window_stops_at_today_for_current_year():
    assert laqn.window(2025,date(2026,12,6))==(date(2025,1,1),date(2026,1,1))
    assert laqn.window(2026,date(2026,12,6))==(date(2026,1,1),date(2026,12,6))


def test_laqn_rejects_truncated_and_error_responses():
    good=csv_bytes([['BQ7','PM2.5','05/12/2026 23:00','1.0','ug m-3','P']])
    assert len(laqn.validate(good,date(2026,12,6)))==1
    truncated=csv_bytes([['BQ7','PM2.5','04/12/2026 23:00','1.0','ug m-3','P']])
    with pytest.raises(ValueError):laqn.validate(truncated,date(2026,12,6))
    with pytest.raises(ValueError):laqn.validate(b'<html>error</html>',date(2026,12,6))


def test_laqn_year_is_final_only_when_complete_and_ratified(tmp_path,monkeypatch):
    monkeypatch.setattr(laqn,'LAQN_RAW',tmp_path/'raw');monkeypatch.setattr(laqn,'ROOT',tmp_path)
    config={'laqn':{'timeout_seconds':1,'user_agent':'test'}}
    for year,qa,expect in [(2025,'R',True),(2025,'P',False)]:
        target=tmp_path/'raw'/'BQ7'/f'BQ7_{year}_20261206.csv'
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(csv_bytes([['BQ7','PM2.5','31/12/2025 23:00','2.0','ug m-3',qa]]))
        entry=laqn.fetch_one('BQ7',['PM25m'],year,config,date(2026,12,6))
        assert entry['final'] is expect
        target.unlink()
    target=tmp_path/'raw'/'BQ7'/'BQ7_2026_20261206.csv'
    target.write_bytes(csv_bytes([['BQ7','PM2.5','05/12/2026 23:00','2.0','ug m-3','R']]))
    assert laqn.fetch_one('BQ7',['PM25m'],2026,config,date(2026,12,6))['final'] is False


def test_era5_only_requests_published_unprocessed_months(tmp_path,monkeypatch):
    monkeypatch.setattr(era5,'WEATHER',tmp_path)
    config={'start_year':2026,'era5':{'availability_lag_days':6}}
    state={'era5':{'jobs':{'a':{'year':2026,'months':[1,2],'status':'QUEUED'}}}}
    path=era5.month_path(2026,3);path.parent.mkdir(parents=True);path.touch()
    blocks=era5.missing_blocks(config,state,date(2026,12,6))
    assert blocks=={2026:[4,5,6,7,8,9,10]}  # Jan-Feb queued, Mar done, Nov not yet published
    assert era5.missing_blocks(config,state,date(2026,12,7))[2026][-1]==11


def test_cleaning_rules(monkeypatch,tmp_path):
    hours=pd.date_range('2025-01-01',periods=4,freq='h',tz='UTC')
    long=pd.DataFrame({'source_station_id':['A']*4+['B']*4+['B']*4,
                       'utc_timestamp':list(hours)*3,
                       'code':['PM25m']*4+['PM25m']*4+['FINE']*4,
                       'value':[5.0,-1.0,2000.0,np.nan, np.nan,np.nan,np.nan,np.nan, 10.6,10.6,np.nan,10.6],
                       'qa':['R','R','R','', '','','','', 'R','R','','P']})
    monkeypatch.setattr(clean,'read_laqn',lambda files,species:long)
    monkeypatch.setattr(clean,'read_weather',lambda years:pd.DataFrame(columns=['source_station_id','utc_timestamp']+clean.ERA5_COLUMNS))
    monkeypatch.setattr(clean,'station_static',lambda s:pd.DataFrame({'source_station_id':s}))
    files=[('A',2025,{'end_exclusive':'2025-01-01T04:00:00+00:00','sha256':'x'})]
    monkeypatch.setattr(clean,'latest_laqn',lambda state,config:files)
    config={'start_year':2025,'stations':['A','B'],'species':['PM25m','FINE'],
            'cleaning':{'target_species':'PM25m','accepted_qa':['R'],'negative_policy':'mask',
                        'max_plausible_ug_m3':1000.0,'age_cap_hours':2,
                        'fidas_fine_fill':{'enabled':True,'stations':['B'],'divisor':1.06}}}
    out,_=clean.build(config,{})
    a=out[out.source_station_id=='A']
    assert a.pm25_target_valid.tolist()==[True,False,False,False]  # negative masked, 2000 implausible
    assert a.PM25m_negative.tolist()==[False,True,False,False]
    assert a.PM25m_raw.iloc[2]==2000.0  # raw value always kept
    assert a.pm25_target_age_h.tolist()==[0,1,2,2]  # capped at 2 h
    b=out[out.source_station_id=='B']
    assert b.pm25_target_source.tolist()==['FINE/1.06','FINE/1.06','','']  # P row not accepted
    assert b.pm25_target.iloc[0]==pytest.approx(10.0)
    assert not out.era5_available.any()


def test_spike_and_pm25_above_pm10_are_flagged_not_removed():
    hours=pd.date_range('2025-01-01',periods=30,freq='h',tz='UTC')
    out=pd.DataFrame({'source_station_id':'A','utc_timestamp':hours})
    pm25=np.full(30,5.0);pm25[15]=200.0
    out['PM25m_raw']=pm25;out['PM25m_valid']=True;out['PM25m_clean']=pm25
    out['PM10m_raw']=np.full(30,10.0);out['PM10m_valid']=True;out['PM10m_clean']=out.PM10m_raw
    clean.add_consistency_flags(out,{'age_cap_hours':5,'flags':{}})
    assert out.PM25m_spike.tolist()==[i==15 for i in range(30)]
    assert out.PM25m_above_PM10m.sum()==1 and out.PM25m_valid.all()
    clean.add_consistency_flags(out,{'age_cap_hours':5,'flags':{'mask_spikes':True}})
    assert not out.PM25m_valid.iloc[15] and out.PM25m_age_h.iloc[15]==1
