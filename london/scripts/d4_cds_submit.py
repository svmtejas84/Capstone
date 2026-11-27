#!/usr/bin/env python3
"""Submit one distinct bounded D4 month after read-only job recovery.

At most three CDS jobs may be queued/running at once. Provider IDs are saved
immediately, and no unknown or already completed job can be bypassed.
"""
import argparse
import json
from datetime import datetime, timezone

from d4_cds_ledger import bootstrap, save_ledger
from d4_cds_recover import authenticated_client, sync, STATUS


def reconcile_2021(rows):
    pilot=next(r for r in rows if r['plan_id']=='era5_2021_annual')
    months=[r for r in rows if r['plan_id'].startswith('era5_2021') and r['plan_id']!='era5_2021_annual']
    if pilot['last_observed_status']=='SAVED':
        for row in months:
            if row['last_observed_status']=='DEFERRED_PILOT':
                row['last_observed_status']='COVERED_BY_ANNUAL'
                row['note']='immutable 2021 annual source replaces monthly downloads'
    elif pilot['last_observed_status'] in ('FAILED','EXPIRED'):
        for row in months:
            if row['last_observed_status']=='DEFERRED_PILOT':
                row['last_observed_status']='PLANNED'
                row['note']='monthly fallback after confirmed annual pilot failure/expiry'
    return rows


def submit_one(plan_id):
    client=authenticated_client()
    rows=reconcile_2021(sync(client))
    save_ledger(rows)
    blockers=[r for r in rows if r['last_observed_status'] in ('SUBMITTING','SUBMITTED_UNKNOWN','UNKNOWN','COMPLETED','FAILED','EXPIRED')]
    if blockers:
        raise RuntimeError('resolve unknown/completed CDS jobs before a new request')
    outstanding=sum(r['last_observed_status'] in ('QUEUED','RUNNING') for r in rows)
    if outstanding>=3:
        raise RuntimeError('three CDS jobs are already queued/running; bounded queue limit reached')
    selected=next((r for r in rows if r['plan_id']==plan_id),None)
    if selected is None or selected['last_observed_status']!='PLANNED':
        raise RuntimeError('request is not a currently planned, unsent partition')
    if not plan_id.startswith('era5_20') or plan_id.endswith('_annual'):
        raise RuntimeError('only planned monthly partitions may be submitted')
    # An initial validated sample permits only the first full-month pilot.
    # Both independent samples are needed before expanding beyond it.
    from d4_cds_fetch import SAMPLE_VALIDATION,CAP
    if not SAMPLE_VALIDATION.exists():raise RuntimeError('source-sample validation missing')
    audit=json.loads(SAMPLE_VALIDATION.read_text())
    fully_validated=(audit.get('status')=='PASS' and
                     set(audit.get('sample_request_ids',[]))=={'sample_20220115','sample_20230715'})
    initial_month=(audit.get('status')=='PASS_INITIAL' and
                   audit.get('sample_request_ids')==['sample_20220115'] and plan_id=='era5_202201')
    if not (fully_validated or initial_month):
        raise RuntimeError('only the January 2022 month pilot is allowed before two-sample validation')
    raw_bytes=sum(int(r['bytes'] or 0) for r in rows if r['last_observed_status']=='SAVED')
    if raw_bytes+int(audit['estimated_max_month_bytes'])>CAP:
        raise RuntimeError('1 GiB bounded raw budget would be exceeded')
    # Persist intent before the network POST. An interrupted submit is recovered
    # by exact request signature, never silently repeated.
    selected['last_observed_status']='SUBMITTING'
    selected['submitted_utc']=datetime.now(timezone.utc).isoformat()
    selected['note']='submission intent persisted before network POST; reconcile before retry'
    save_ledger(rows)
    try:
        remote=client.submit(selected['dataset'],json.loads(selected['request_json']))
    except Exception:
        selected['last_observed_status']='SUBMITTED_UNKNOWN'
        selected['note']='network submit outcome unknown; recover exact request before any retry'
        save_ledger(rows)
        raise
    selected['provider_request_id']=remote.request_id
    selected['submitted_utc']=remote.created_at.astimezone(timezone.utc).isoformat()
    selected['last_checked_utc']=datetime.now(timezone.utc).isoformat()
    selected['last_observed_status']=STATUS.get(remote.status,'UNKNOWN')
    selected['note']='submitted once via official client; provider ID persisted; no blocking wait'
    save_ledger(rows)
    print('SUBMITTED',plan_id,selected['last_observed_status'],remote.request_id)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('plan_id',help='one exact monthly plan ID, e.g. era5_202201')
    args=parser.parse_args()
    try:submit_one(args.plan_id)
    except Exception as exc:
        print('D4_SUBMISSION_STOP',type(exc).__name__)
        raise SystemExit(2)
