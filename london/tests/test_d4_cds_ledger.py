"""D4 ledger recovery rules; these tests never contact CDS."""
import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import d4_cds_ledger as ledger
from d4_cds_validate_source import expected_hours,validate_grib
from d4_cds_submit import reconcile_2021, reconcile_annual
import d4_cds_submit
import d4_cds_fetch


def test_request_match_requires_same_scientific_selection():
    wanted={'year':['2021'],'variable':['10m_u_component_of_wind','2m_temperature'],
            'area':[51.85,-.75,51.15,.5]}
    reordered={'area':['51.85','-0.75','51.15','0.5'],
               'variable':['2m_temperature','10m_u_component_of_wind'],'year':['2021'],'extra':'provider'}
    assert ledger.request_matches(reordered,wanted)
    reordered['area']=[-.75,51.85,51.15,.5]
    assert not ledger.request_matches(reordered,wanted)
    reordered['area']=wanted['area']
    reordered['year']=['2022']
    assert not ledger.request_matches(reordered,wanted)


def test_expected_hours_skips_nonexistent_calendar_days():
    request={'year':['2021'],'month':['02'],'day':[f'{d:02d}' for d in range(1,32)],
             'time':[f'{h:02d}:00' for h in range(24)]}
    assert len(expected_hours(request))==28*24


def test_bootstrap_is_idempotent(tmp_path,monkeypatch):
    monkeypatch.setattr(ledger,'LEDGER',tmp_path/'ledger.csv')
    first=ledger.bootstrap()
    original=(tmp_path/'ledger.csv').read_bytes()
    second=ledger.bootstrap()
    assert len(first)==54 and first==second
    assert original==(tmp_path/'ledger.csv').read_bytes()


def test_native_source_sample_against_planned_hours():
    with ledger.MONTHLY.open(newline='') as handle:
        row=next(r for r in csv.DictReader(handle) if r['request_id']=='sample_20220115')
    source=ledger.ROOT/row['target_path']
    if not source.exists():pytest.skip('immutable CDS source sample not available')
    result=validate_grib(source,json.loads(row['request_json']))
    assert result['utc_hours']==24
    assert result['messages']==144
    assert result['station_coordinates_covered']==158


def test_annual_pilot_prevents_duplicate_2021_months():
    rows=ledger.planned_rows()
    pilot=next(r for r in rows if r['plan_id']=='era5_2021_annual')
    pilot['last_observed_status']='SAVED'
    reconcile_2021(rows)
    assert all(r['last_observed_status']=='COVERED_BY_ANNUAL'
               for r in rows if r['plan_id'].startswith('era5_2021') and r is not pilot)


def test_confirmed_annual_failure_enables_monthly_fallback():
    rows=ledger.planned_rows()
    pilot=next(r for r in rows if r['plan_id']=='era5_2021_annual')
    pilot['last_observed_status']='FAILED'
    reconcile_2021(rows)
    assert all(r['last_observed_status']=='PLANNED'
               for r in rows if r['plan_id'].startswith('era5_2021') and r is not pilot)


def test_old_fetch_refuses_duplicate_queued_job(tmp_path,monkeypatch):
    monkeypatch.setattr(d4_cds_fetch,'ROOT',tmp_path)
    manifest=tmp_path/'plan.csv'
    fields=['request_id','kind','dataset','year','month','utc_days','request_json','target_path',
            'status','bytes','sha256','retrieved_utc','note']
    with manifest.open('w',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=fields)
        writer.writeheader()
        writer.writerow({'request_id':'sample_pending','kind':'SAMPLE','dataset':'example',
                         'request_json':'{}','target_path':'data/raw/sample.grib','status':'QUEUED'})
    with pytest.raises(RuntimeError,match='refusing duplicate submission'):
        d4_cds_fetch.fetch('sample_pending',manifest)


def test_monthly_submit_respects_three_job_queue_limit(monkeypatch):
    rows=ledger.planned_rows()
    for name in ('sample_20230715','era5_2021_annual','era5_202202'):
        next(r for r in rows if r['plan_id']==name)['last_observed_status']='QUEUED'
    class NoSubmit:
        def submit(self,*args,**kwargs):
            raise AssertionError('a fourth CDS job was submitted')
    monkeypatch.setattr(d4_cds_submit,'authenticated_client',lambda:NoSubmit())
    monkeypatch.setattr(d4_cds_submit,'sync',lambda client:rows)
    monkeypatch.setattr(d4_cds_submit,'save_ledger',lambda rows:None)
    with pytest.raises(RuntimeError,match='bounded queue limit reached'):
        d4_cds_submit.submit_one('era5_202201')


def pre_annual_rows():
    """Planned rows as they stood before the 2022-2024 annual jobs ran.

    planned_rows() reads the live plan CSVs, whose statuses advance as data
    arrives; reset them so these tests do not depend on acquisition progress.
    """
    rows=ledger.planned_rows()
    for row in rows:
        pid=row['plan_id']
        if pid in ('era5_2022_annual','era5_2023_annual','era5_2024_annual') or (
                pid.startswith(('era5_2022','era5_2023','era5_2024')) and not pid.endswith('_annual')
                and pid not in ('era5_202201','era5_202202','era5_202203','era5_202204')):
            row['last_observed_status']='PLANNED'
    return rows


def test_annual_request_defers_unsaved_and_expired_months_only():
    rows=pre_annual_rows()
    by_id={r['plan_id']:r for r in rows}
    by_id['era5_202201']['last_observed_status']='SAVED'
    by_id['era5_202205'].update(last_observed_status='RESULTS_EXPIRED',provider_request_id='old-id')
    by_id['era5_2022_annual']['last_observed_status']='QUEUED'
    reconcile_annual(rows)
    assert by_id['era5_202201']['last_observed_status']=='SAVED'
    assert by_id['era5_202205']['last_observed_status']=='DEFERRED_ANNUAL'
    assert 'old-id' in by_id['era5_202205']['note']
    assert by_id['era5_202312']['last_observed_status']=='DEFERRED_ANNUAL'
    by_id['era5_2022_annual']['last_observed_status']='SAVED'
    reconcile_annual(rows)
    assert by_id['era5_202201']['last_observed_status']=='SAVED'
    assert {by_id[f'era5_2022{m:02d}']['last_observed_status'] for m in range(1,13)}<={'SAVED','COVERED_BY_ANNUAL'}
    assert by_id['era5_202205']['last_observed_status']=='COVERED_BY_ANNUAL'


def test_failed_annual_restores_deferred_months():
    rows=pre_annual_rows()
    by_id={r['plan_id']:r for r in rows}
    reconcile_annual(rows)
    assert by_id['era5_202307']['last_observed_status']=='DEFERRED_ANNUAL'
    by_id['era5_2023_annual']['last_observed_status']='FAILED'
    reconcile_annual(rows)
    assert all(by_id[f'era5_2023{m:02d}']['last_observed_status']=='PLANNED' for m in range(1,13))
