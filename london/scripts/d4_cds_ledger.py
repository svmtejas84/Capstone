#!/usr/bin/env python3
"""Persistent D4 CDS request ledger; no credential values are stored here."""
import csv
import hashlib
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RESULTS=ROOT/'results/d4_meteorology'
MONTHLY=RESULTS/'cds_era5_request_plan.csv'
ANNUAL=RESULTS/'cds_era5_annual_request_plan.csv'
LEDGER=RESULTS/'cds_request_ledger.csv'
FIELDS=('plan_id','dataset','request_json','request_sha256','provider_request_id',
        'submitted_utc','last_observed_status','last_checked_utc','completed_utc',
        'destination','bytes','sha256','retry_count','note')


def load_plan(path):
    with path.open(newline='') as handle:
        return list(csv.DictReader(handle))


def request_hash(request):
    return hashlib.sha256(json.dumps(request,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def planned_rows():
    monthly=load_plan(MONTHLY)
    annual=load_plan(ANNUAL)
    selected=[r for r in monthly if r['kind']=='SAMPLE' or r['year'] in ('2021','2022','2023','2024')]
    # Every annual request is tracked. Years without a saved monthly source are
    # acquired as one annual job (fewer provider queue waits than 12 monthly jobs).
    selected += [r for r in annual if r['request_id'] in {f'era5_{y}_annual' for y in range(2021,2025)}]
    result=[]
    for row in selected:
        request=json.loads(row['request_json'])
        status=('SAVED' if row['status'] in ('SAVED','CACHED') else
                'SUBMITTED_UNKNOWN' if row['status']=='SUBMITTED_PENDING' else
                'DEFERRED_PILOT' if row['kind']=='MONTH' and row['year']=='2021' else 'PLANNED')
        result.append({'plan_id':row['request_id'],'dataset':row['dataset'],
                       'request_json':json.dumps(request,sort_keys=True,separators=(',',':')),
                       'request_sha256':request_hash(request),'provider_request_id':'',
                       'submitted_utc':'','last_observed_status':status,'last_checked_utc':'',
                       'completed_utc':row['retrieved_utc'] if status=='SAVED' else '',
                       'destination':row['target_path'],'bytes':row['bytes'] if status=='SAVED' else '',
                       'sha256':row['sha256'] if status=='SAVED' else '',
                       'retry_count':'0','note':row['note']})
    return result


def load_ledger():
    if not LEDGER.exists():
        return []
    with LEDGER.open(newline='') as handle:
        rows=list(csv.DictReader(handle))
    if any(tuple(r)!=FIELDS for r in rows):
        raise ValueError('ledger schema differs from expected')
    return rows


def save_ledger(rows):
    if len({r['plan_id'] for r in rows})!=len(rows):
        raise ValueError('duplicate ledger plan_id')
    temp=LEDGER.with_suffix('.csv.part')
    with temp.open('w',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=FIELDS,lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
        handle.flush();os.fsync(handle.fileno())
    os.replace(temp,LEDGER)


def bootstrap():
    planned=planned_rows()
    current={r['plan_id']:r for r in load_ledger()}
    for row in planned:
        if row['plan_id'] in current:
            old=current[row['plan_id']]
            if old['request_sha256']!=row['request_sha256'] or old['destination']!=row['destination']:
                raise ValueError('request plan changed for '+row['plan_id'])
        else:
            current[row['plan_id']]=row
    ordered=[current[r['plan_id']] for r in planned]
    if ordered!=load_ledger():
        save_ledger(ordered)
    return ordered


def canonical_request(request):
    """Normalize only inconsequential list ordering for provider reconciliation."""
    result={}
    unordered={'product_type','variable','year','month','day','time'}
    for key,value in request.items():
        if isinstance(value,list) and key in unordered:
            result[key]=sorted(str(x) for x in value)
        elif key=='area' and isinstance(value,list):
            result[key]=[float(x) for x in value]
        else:
            result[key]=value
    return result


def request_matches(provider,planned):
    """Require every planned key to match; provider may add ancillary keys."""
    provider=canonical_request(provider)
    planned=canonical_request(planned)
    return all(key in provider and provider[key]==value for key,value in planned.items())


if __name__=='__main__':
    rows=bootstrap()
    from collections import Counter
    print('LEDGER',len(rows),dict(Counter(r['last_observed_status'] for r in rows)))
