"""Offline tests for the restartable tqdm watcher and interrupted downloads."""
import csv
import fcntl
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import d4_cds_watch as watch
import d4_cds_resume_once as once
import d4_cds_recover as recover


def test_progress_snapshot_separates_raw_processed_integrated(tmp_path,monkeypatch):
    ledger=tmp_path/'ledger.csv'
    rows=[{'plan_id':'era5_2021_annual','last_observed_status':'SAVED','bytes':'100'},
          {'plan_id':'era5_202201','last_observed_status':'SAVED','bytes':'20'},
          {'plan_id':'era5_202202','last_observed_status':'QUEUED','bytes':''}]
    for year in range(2021,2025):
        for month in range(1,13):
            key=f'era5_{year}{month:02d}'
            if not any(row['plan_id']==key for row in rows):
                rows.append({'plan_id':key,'last_observed_status':'PLANNED','bytes':''})
    with ledger.open('w',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=['plan_id','last_observed_status','bytes'])
        writer.writeheader();writer.writerows(rows)
    monkeypatch.setattr(watch,'LEDGER',ledger)
    monkeypatch.setattr(watch,'WEATHER',tmp_path/'weather')
    monkeypatch.setattr(watch,'INTEGRATED',tmp_path/'integrated')
    for year,month in [(2021,1),(2022,1)]:
        path=watch.WEATHER/f'year={year}'/f'month={month:02d}'/f'era5_station_hour_{year}{month:02d}.parquet'
        path.parent.mkdir(parents=True,exist_ok=True);path.touch()
    integrated=watch.INTEGRATED/'year=2021'/'london_retrospective_d4_2021.parquet'
    integrated.parent.mkdir(parents=True,exist_ok=True);integrated.touch()
    state=watch.snapshot()
    assert state['raw_months']==13
    assert state['processed_months']==2
    assert state['processed_by_year']=={2021:1,2022:1,2023:0,2024:0}
    assert state['integrated_years']==1
    assert state['queued']==1 and state['saved_raw_bytes']==120


def test_phase_file_is_atomic_and_run_specific(tmp_path,monkeypatch):
    file=tmp_path/'phase.json'
    monkeypatch.setattr(once,'PHASE_FILE',file)
    monkeypatch.setattr(watch,'PHASE_FILE',file)
    monkeypatch.setenv('D4_WATCH_RUN_ID','current')
    once.phase('process_month','2022-06')
    assert watch.phase_for('current')['detail']=='2022-06'
    assert watch.phase_for('old')=={}
    assert not file.with_suffix('.json.part').exists()


def test_completed_job_reuses_id_after_interrupted_partial(tmp_path,monkeypatch):
    monkeypatch.setattr(recover,'ROOT',tmp_path)
    destination=tmp_path/'data/raw/weather.grib'
    destination.parent.mkdir(parents=True,exist_ok=True)
    part=destination.with_suffix('.grib.part')
    part.write_bytes(b'broken partial')
    row={'plan_id':'sample_test','last_observed_status':'COMPLETED',
         'provider_request_id':'existing-provider-id','destination':'data/raw/weather.grib',
         'request_json':'{}','sha256':'','completed_utc':'','bytes':'','note':''}
    monkeypatch.setattr(recover,'validate_grib',
                        lambda path,request: {'utc_hours':24} if Path(path).read_bytes()==b'GRIBcomplete' else
                        (_ for _ in ()).throw(ValueError('incomplete')))
    monkeypatch.setattr(recover,'read_manifest',lambda path:[{'request_id':'sample_test','status':'COMPLETED'}])
    monkeypatch.setattr(recover,'write_manifest',lambda rows,path:None)
    monkeypatch.setattr(recover,'save_ledger',lambda rows:None)
    class Client:
        calls=[]
        def download_results(self,request_id,target):
            self.calls.append(request_id)
            Path(target).write_bytes(b'GRIBcomplete')
    client=Client()
    recover.download_completed(client,[row])
    assert client.calls==['existing-provider-id']
    assert destination.read_bytes()==b'GRIBcomplete'
    assert not part.exists()
    assert row['last_observed_status']=='SAVED'


def test_poll_interval_is_bounded_before_any_bar_or_network():
    with pytest.raises(ValueError,match='at least 60'):
        watch.watch(10,False,0,60,3)


def test_second_watcher_exits_before_any_cycle(tmp_path,monkeypatch):
    monkeypatch.setattr(watch,'WATCH_LOGS',tmp_path)
    lock=(tmp_path/'watch.lock').open('a+')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    try:
        assert watch.watch(60,False,0,60,3)==2
    finally:
        fcntl.flock(lock,fcntl.LOCK_UN)
        lock.close()


def test_expired_provider_results_are_recorded_not_raised(tmp_path,monkeypatch):
    import requests
    monkeypatch.setattr(recover,'ROOT',tmp_path)
    row={'plan_id':'era5_202205','last_observed_status':'COMPLETED',
         'provider_request_id':'expired-id','destination':'data/raw/weather.grib',
         'request_json':'{}','sha256':'','completed_utc':'','bytes':'','note':''}
    manifest=[{'request_id':'era5_202205','status':'COMPLETED','note':''}]
    monkeypatch.setattr(recover,'read_manifest',lambda path:manifest)
    monkeypatch.setattr(recover,'write_manifest',lambda rows,path:None)
    monkeypatch.setattr(recover,'save_ledger',lambda rows:None)
    class Response:status_code=404
    class Client:
        def download_results(self,request_id,target):
            raise requests.HTTPError('404 Client Error\nresults expired',response=Response())
    recover.download_completed(Client(),[row])
    assert row['last_observed_status']=='RESULTS_EXPIRED'
    assert row['provider_request_id']=='expired-id'
    assert manifest[0]['status']=='RESULTS_EXPIRED'
    assert not (tmp_path/'data/raw/weather.grib').exists()


def test_other_download_errors_still_stop(tmp_path,monkeypatch):
    import requests
    monkeypatch.setattr(recover,'ROOT',tmp_path)
    row={'plan_id':'era5_202205','last_observed_status':'COMPLETED',
         'provider_request_id':'id','destination':'data/raw/weather.grib',
         'request_json':'{}','sha256':'','completed_utc':'','bytes':'','note':''}
    class Response:status_code=500
    class Client:
        def download_results(self,request_id,target):
            raise requests.HTTPError('500 Server Error',response=Response())
    with pytest.raises(requests.HTTPError):
        recover.download_completed(Client(),[row])
