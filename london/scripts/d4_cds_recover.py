#!/usr/bin/env python3
"""Recover existing CDS jobs by provider ID; never submit on recovery.

This program prints no credentials or provider response bodies. The private
CDS configuration is read only after a private-file and authentication check.
"""
import argparse
import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from d4_cds_ledger import ROOT, LEDGER, bootstrap, save_ledger, request_matches
from d4_cds_fetch import sha256, read_manifest, write_manifest
from d4_cds_validate_source import validate_grib

STATUS={'accepted':'QUEUED','running':'RUNNING','successful':'COMPLETED',
        'failed':'FAILED','rejected':'FAILED','expired':'EXPIRED'}
MAX_JOBS=100


def utc(value):
    return value.astimezone(timezone.utc).isoformat() if value else ''


def credential_private():
    path=Path.home()/'.cdsapirc'
    if not path.is_file() or path.stat().st_mode & 0o077:
        raise RuntimeError('private CDS credential missing or permissions broader than 0600')
    return True


def authenticated_client():
    credential_private()
    import cdsapi
    wrapper=cdsapi.Client(quiet=True,progress=False,timeout=30,retry_max=2,sleep_max=5)
    wrapper.client.check_authentication()
    return wrapper.client


def enumerate_jobs(client):
    """Return recent remote objects without submitting or deleting jobs."""
    result=[]
    page=client.get_jobs(limit=100,sortby='-created')
    while page is not None and len(result)<MAX_JOBS:
        ids=page.request_ids
        for request_id in ids:
            try:
                result.append(client.get_remote(request_id))
            except Exception:
                # Failure to inspect one job does not imply its state.
                continue
        page=page.next
    return result


def sync(client):
    rows=bootstrap()
    needing=[r for r in rows if r['last_observed_status'] in
             ('SUBMITTING','SUBMITTED_UNKNOWN','UNKNOWN','QUEUED','RUNNING','COMPLETED')]
    jobs=enumerate_jobs(client) if any(not r['provider_request_id'] for r in needing) else []
    checked=datetime.now(timezone.utc).isoformat()
    for row in needing:
        remote=None
        if row['provider_request_id']:
            # A transient provider/network failure is retried by the watcher.
            # It must not turn a known job into an invented terminal status.
            remote=client.get_remote(row['provider_request_id'])
        else:
            wanted=json.loads(row['request_json'])
            matches=[]
            for job in jobs:
                try:
                    if job.collection_id==row['dataset'] and request_matches(job.request,wanted):
                        matches.append(job)
                except Exception:
                    continue
            if len(matches)==1:
                remote=matches[0]
            elif len(matches)>1:
                row['last_observed_status']='UNKNOWN'
                row['last_checked_utc']=checked
                row['note']=f'{len(matches)} matching provider jobs; inspect before binding one ID'
                continue
            else:
                row['last_observed_status']='UNKNOWN'
                row['last_checked_utc']=checked
                row['note']='no exact provider job matched in bounded recent-job scan; status not inferred'
                continue
        row['provider_request_id']=remote.request_id
        row['submitted_utc']=utc(remote.created_at)
        row['last_observed_status']=STATUS.get(remote.status,'UNKNOWN')
        row['last_checked_utc']=checked
        row['completed_utc']=utc(remote.finished_at) if remote.status=='successful' else ''
        row['note']='recovered from official CDS job API; no duplicate request submitted'
    save_ledger(rows)
    for row in needing:
        if not row['provider_request_id'] or row['last_observed_status'] not in ('QUEUED','RUNNING','COMPLETED','FAILED','EXPIRED'):
            continue
        plan=(ROOT/'results/d4_meteorology/cds_era5_annual_request_plan.csv' if row['plan_id'].endswith('_annual')
              else ROOT/'results/d4_meteorology/cds_era5_request_plan.csv')
        planned=read_manifest(plan)
        entry=next(x for x in planned if x['request_id']==row['plan_id'])
        if entry['status']!=row['last_observed_status'] or row['provider_request_id'] not in entry['note']:
            entry['status']=row['last_observed_status']
            entry['note']='official CDS job '+row['provider_request_id']+'; latest status '+row['last_observed_status']
            write_manifest(planned,plan)
    for row in needing:
        print(row['plan_id'],row['last_observed_status'],row['provider_request_id'] or 'NO_MATCH')
    return rows


def results_expired(exc):
    """True only for the provider's explicit 404 'results expired' response."""
    response=getattr(exc,'response',None)
    return getattr(response,'status_code',None)==404 and 'expired' in str(exc).lower()


def download_completed(client, rows):
    """Download only successful jobs; safely recover interrupted local transfers."""
    for row in rows:
        if row['last_observed_status']!='COMPLETED' or not row['provider_request_id']:
            continue
        destination=ROOT/row['destination']
        request=json.loads(row['request_json'])
        plan=(ROOT/'results/d4_meteorology/cds_era5_annual_request_plan.csv' if row['plan_id'].endswith('_annual')
              else ROOT/'results/d4_meteorology/cds_era5_request_plan.csv')

        def commit_source(evidence):
            digest=sha256(destination)
            if row['sha256'] and digest!=row['sha256']:
                raise ValueError('existing raw SHA mismatch: '+row['plan_id'])
            row.update(last_observed_status='SAVED',bytes=str(destination.stat().st_size),sha256=digest,
                       completed_utc=row['completed_utc'] or datetime.now(timezone.utc).isoformat(),
                       note=f"immutable recovered CDS GRIB; validated {evidence['utc_hours']} UTC hours x 6 fields")
            planned=read_manifest(plan)
            selected=next(x for x in planned if x['request_id']==row['plan_id'])
            selected.update(status='SAVED',bytes=row['bytes'],sha256=digest,
                            retrieved_utc=datetime.now(timezone.utc).isoformat(),
                            note=f"recovered by provider request ID; validated {evidence['utc_hours']} UTC hours x 6 fields")
            write_manifest(planned,plan)
            save_ledger(rows)
            print('DOWNLOADED',row['plan_id'],row['bytes'],digest)

        if destination.exists():
            commit_source(validate_grib(destination,request))
            continue
        temporary=destination.with_suffix(destination.suffix+'.part')
        if temporary.exists():
            try:
                evidence=validate_grib(temporary,request)
            except Exception:
                # A partial transfer is not an immutable source. Record its
                # checksum, then remove it before retrying the same provider ID.
                row['note']=f"discarded incomplete local .part ({temporary.stat().st_size} bytes; sha256 {sha256(temporary)}); provider job retained"
                save_ledger(rows)
                temporary.unlink()
            else:
                os.link(temporary,destination)
                temporary.unlink()
                commit_source(evidence)
                continue
        destination.parent.mkdir(parents=True,exist_ok=True)
        try:
            client.download_results(row['provider_request_id'],str(temporary))
        except Exception as exc:
            if not results_expired(exc):
                raise
            # The provider job succeeded but its result file was purged before
            # download. Record that fact; the job ID is kept, nothing is resubmitted here.
            if temporary.exists():temporary.unlink()
            row['last_observed_status']='RESULTS_EXPIRED'
            row['note']='provider job succeeded but results expired before download; needs a new request'
            planned=read_manifest(plan)
            selected=next(x for x in planned if x['request_id']==row['plan_id'])
            selected.update(status='RESULTS_EXPIRED',
                            note='official CDS job '+row['provider_request_id']+' results expired before download')
            write_manifest(planned,plan)
            save_ledger(rows)
            print('RESULTS_EXPIRED',row['plan_id'],row['provider_request_id'])
            continue
        with temporary.open('rb') as handle:
            if handle.read(4)!=b'GRIB':
                raise ValueError('download is not GRIB: '+row['plan_id'])
        if not 0<temporary.stat().st_size<1_073_741_824:
            raise ValueError('download violates bounded source size: '+row['plan_id'])
        evidence=validate_grib(temporary,request)
        os.link(temporary,destination)
        temporary.unlink()
        commit_source(evidence)
    save_ledger(rows)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['auth-check','sync','download'])
    args=parser.parse_args()
    try:
        client=authenticated_client()
        if args.mode=='auth-check':
            print('AUTH_OK_PRIVATE_CREDENTIAL')
            return
        rows=sync(client)
        if args.mode=='download':download_completed(client,rows)
    except Exception as exc:
        print('D4_RECOVERY_STOP',type(exc).__name__)
        raise SystemExit(2)


if __name__=='__main__':main()
